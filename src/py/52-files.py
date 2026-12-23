# Files section: everything the file browser and the editor do, confined to FILE_ROOT.
# Paths cross the network relative to the root ("" is the root, "/"-separated); an absolute path
# is never accepted or returned. Through-paths (list, read, download) are resolved with symlinks
# followed and must stay inside the root. A change (save, upload, new, rename, move, copy, delete,
# permissions, owner) takes the folder's real path, which the listing gives: a path that goes
# through a link is refused (409 through_link), and the folder is opened from the root one part at
# a time without following a link, so a folder a local user swaps for a link can't move the change
# somewhere else. The entry itself is acted on as itself: a link is handled as a link, never its
# target, and never saved through.
import errno
import grp
import io
import os
import pwd
import re
import secrets
import stat
import sys
import threading
import time
import unicodedata
import urllib.parse

MAX_NAME_BYTES = 255
MAX_TEXT_BYTES = 1024 * 1024  # the editor's limit
MAX_DELETE_DEPTH = 64  # one open descriptor per level; macOS allows 256 per process
# Files on these Linux pseudo filesystems make up their size (0, or 4096 in /sys): they are read
# to their end, without waiting, up to MAX_UNSIZED_DOWNLOAD (the editor: MAX_TEXT_BYTES).
PSEUDO_FS = frozenset({"proc", "sysfs", "tracefs", "debugfs", "securityfs", "configfs", "cgroup",
                       "cgroup2", "pstore", "bpf", "efivarfs", "fusectl", "binfmt_misc",
                       "rpc_pipefs", "selinuxfs", "nsfs", "mqueue"})
# On these, reading can take data away from the system (trace pipes) or set something off:
# SimpleAdmin never reads them. /proc/kmsg (the kernel log queue) is refused by name.
UNREADABLE_FS = frozenset({"tracefs", "debugfs", "securityfs", "configfs", "rpc_pipefs",
                           "binfmt_misc", "fusectl", "bpf", "nsfs", "mqueue"})
MAX_UNSIZED_DOWNLOAD = 16 * 1024 * 1024
MAX_LIST_ENTRIES = 50_000  # a listing shows at most this many entries...
LIST_SECONDS = 10.0  # ...read in at most this long, and says when it stopped early
LIST_LINK_SECONDS = 5.0  # links found after this long are listed as links, not followed
MAX_COUNT_ENTRIES = 100_000  # Properties stops counting a folder here...
COUNT_SECONDS = 3.0  # ...or after this long, and says the count is partial
MAX_COPY_ENTRIES = 100_000  # a bigger copy is refused (copy it in parts, or in the terminal)
COPY_COUNT_SECONDS = 30.0  # counting what a copy holds takes at most this long
MAX_SEARCH_RESULTS = 500  # a search stops at this many results...
SEARCH_SECONDS = 20.0  # ...or after this long, and says so
MAX_SEARCH_DEPTH = 32  # folders below the start that a search looks into
MAX_SEARCH_FOLDER_ENTRIES = 100_000  # a search reads at most this many entries of one folder
MAX_SEARCHES = 4  # sessions searching at once
MAX_SEARCH_FILE_BYTES = 2 * 1024 * 1024  # a content search reads files up to this size
MAX_SEARCH_QUERY = 200  # characters
SNIPPET_CHARS = 200
# The real paths whose permissions or owner a change asks about first: these folders and all they
# hold, plus the top folders below (only themselves: what is in /home is the users' own).
SYSTEM_TREES = ("/bin", "/sbin", "/usr", "/lib", "/lib32", "/lib64", "/libx32", "/boot", "/etc",
                "/dev", "/proc", "/sys", "/run", "/System", "/Library", "/private/etc",
                "/private/var/db", "/var/db", "/var/lib")
SYSTEM_FOLDERS = frozenset({"/", "/home", "/Users", "/var", "/private", "/private/var", "/opt",
                            "/root", "/srv", "/tmp", "/private/tmp", "/mnt", "/media", "/Volumes",
                            "/Applications", "/snap"})
# The only disk types a search crosses onto (fail closed: anything else, or a disk whose type
# can't be told, is left out and counted). No network, FUSE, overlay, squashfs, tmpfs or
# removable-media (FAT, exFAT, NTFS) disks.
LOCAL_FS = frozenset({"ext2", "ext3", "ext4", "xfs", "btrfs", "zfs", "f2fs", "apfs", "hfs"})
# Containers' and snaps' own trees, whatever disk they are on: a search doesn't go into them
# (unless it starts inside one).
CONTAINER_TREES = ("/var/lib/docker", "/var/lib/containers", "/var/snap", "/snap")
_COPYING = threading.Lock()  # one copy at a time, so two can't both pass the free-space check
CHUNK = 64 * 1024
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_F_GETPATH = 50  # macOS fcntl: the path of an open descriptor


def fd_path(fd):
    """Where an open descriptor really is, or None when this system can't say."""
    try:
        if sys.platform == "darwin":
            import fcntl
            raw = fcntl.fcntl(fd, _F_GETPATH, b"\0" * 1024)
            return os.fsdecode(raw.split(b"\0", 1)[0]) or None
        return os.readlink("/proc/self/fd/%d" % fd)
    except (OSError, ImportError):
        return None


class FilesError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code


def _not_found():
    return FilesError(404, "not_found", "There is no such file or folder.")


def files_os_error(exc):
    """A FilesError for an OSError a file operation raised; never names a path."""
    known = {errno.ENOTEMPTY: (409, "not_empty", "The folder isn't empty."),
             errno.EROFS: (403, "read_only", "That disk is read-only."),
             errno.ENOSPC: (507, "no_space", "There isn't enough free space."),
             errno.EDQUOT: (507, "no_space", "The disk quota is used up."),
             errno.ENAMETOOLONG: (400, "bad_name", "That name or path is too long."),
             errno.EXDEV: (400, "bad_path", "That can't be moved across disks."),
             errno.ELOOP: (409, "changed", "It changed while this was being done."),
             errno.ENOTDIR: (409, "changed", "It changed while this was being done.")}
    if exc.errno in known:
        return FilesError(*known[exc.errno])
    return FilesError(500, "io_error", "The system refused: %s." % os.strerror(exc.errno or 5))


def _denied(doing):
    return FilesError(403, "permission_denied",
                      "SimpleAdmin's account isn't allowed to %s. Start it as administrator "
                      "(Windows) or with sudo (macOS/Linux), or pick another folder." % doing)


def check_name(name):
    """A single file or folder name, or FilesError bad_name."""
    if not isinstance(name, str) or name in ("", ".", "..") or "/" in name or "\x00" in name \
            or len(name.encode("utf-8", "surrogateescape")) > MAX_NAME_BYTES:
        raise FilesError(400, "bad_name", "Use a name without / that isn't empty, . or .., "
                                          "at most 255 bytes long.")
    return name


def _parts(rel):
    if not isinstance(rel, str):
        raise FilesError(400, "bad_path", "The path must be text.")
    if rel == "":
        return []
    parts = rel.split("/")
    if rel.startswith("/") or any(p in ("", ".", "..") or "\x00" in p for p in parts):
        raise FilesError(400, "bad_path", "That path isn't allowed.")
    return parts


def attachment_header(name):
    """Content-Disposition for a download: an ASCII fallback plus the exact UTF-8 name."""
    fallback = "".join(ch if 32 <= ord(ch) < 127 and ch not in '"\\' else "_" for ch in name)
    return "attachment; filename=\"%s\"; filename*=UTF-8''%s" % (
        fallback, urllib.parse.quote(name.encode("utf-8", "surrogateescape"), safe=""))


class FileArea:
    """Every change happens through a descriptor of the folder it touches, opened and then
    checked to be inside the root (fd_path), so swapping a folder for a link between the check
    and the change can't send a write or delete outside the root."""

    def __init__(self, root):
        _raise_fd_limit()
        # The root as the system names it (fd_path), so a FILE_ROOT typed in another case or
        # Unicode form on macOS compares equal to what descriptors report.
        real = os.path.realpath(os.fspath(root))
        try:
            fd = os.open(real, os.O_RDONLY | _O_DIRECTORY)
        except OSError:
            self.root = real
        else:
            try:
                self.root = fd_path(fd) or real
            finally:
                os.close(fd)

    # ---- resolving

    def _within(self, real):
        return real == self.root or real.startswith(self.root.rstrip(os.sep) + os.sep)

    def _outside(self):
        return FilesError(403, "outside_root", "That is outside the folder SimpleAdmin may "
                                               "use (FILE_ROOT).")

    def inside(self, rel):
        """The real path of rel with every link followed; FilesError unless it is inside."""
        real = os.path.realpath(os.path.join(self.root, *_parts(rel)))
        if not self._within(real):
            raise self._outside()
        return real

    def unlinked(self, rel):
        """The real path of the folder rel for a change: rel must name it with no link on the
        way (FilesError through_link otherwise), so the change acts where the admin looked."""
        parts = _parts(rel)
        real = self.inside(rel)
        if not _same_place(real, os.path.join(self.root, *parts) if parts else self.root):
            raise _through_link()
        return real

    def entry(self, rel):
        """(real parent folder, name) for acting on the entry itself, not where it points. The
        parent is named with no link on the way (unlinked); open it with _exact_folder_fd."""
        parts = _parts(rel)
        if not parts:
            raise FilesError(400, "bad_path", "That can't be done to the top folder.")
        name = check_name(parts[-1])
        return self.unlinked("/".join(parts[:-1])), name

    def rel(self, real):
        return "" if real == self.root else os.path.relpath(real, self.root).replace(os.sep, "/")

    def _checked(self, fd, real):
        """fd, after making sure the opened object is inside the root (closes it otherwise).
        Where the system can't name the descriptor, nothing is done."""
        where = fd_path(fd)
        if where is None:  # fail closed: without it the check could be raced
            os.close(fd)
            raise FilesError(500, "cannot_verify", "This system can't confirm where a file is "
                                                    "(no /proc), so Files is unavailable.")
        # The kernel's answer is already canonical: resolving it again would walk the live tree.
        # Something removed meanwhile (Linux then adds " (deleted)" to the path) has no links
        # left; a name that merely ends in " (deleted)" is an ordinary name.
        gone = where.endswith(" (deleted)") and os.fstat(fd).st_nlink == 0
        if gone or not self._within(where):
            os.close(fd)
            raise self._outside()
        return fd

    def _open_real(self, real, flags, doing):
        try:
            fd = os.open(real, flags | os.O_NONBLOCK | _O_NOFOLLOW)
        except FileNotFoundError:
            raise _not_found() from None
        except PermissionError:
            raise _denied(doing) from None
        except OSError as exc:
            # real has every link resolved, so a link here appeared after the check.
            if exc.errno == errno.ELOOP or os.path.islink(real):
                raise self._outside() from None
            if exc.errno == errno.ENOTDIR:
                raise FilesError(400, "not_a_folder", "That is a file, not a folder.") from None
            raise
        return self._checked(fd, real)

    def _folder_fd(self, real, doing="open this folder"):
        fd = self._open_real(real, os.O_RDONLY | _O_DIRECTORY, doing)
        if not stat.S_ISDIR(os.fstat(fd).st_mode):
            os.close(fd)
            raise FilesError(400, "not_a_folder", "That is a file, not a folder.")
        return fd

    def _exact_folder_fd(self, real, doing="open this folder", reading=False):
        """A descriptor of the folder at real (a path inside the root with no links), opened
        from the root's descriptor one folder at a time, never following a link: a folder on
        the way swapped for a link since the path was resolved gives FilesError through_link
        (or outside_root), and nothing is done. No path is compared by its spelling, so another
        name the system has for a folder (macOS firmlinks) makes no difference. The folders on
        the way are opened for search only where the system can (Linux O_PATH, macOS O_SEARCH),
        so they needn't be listable; so is the last one with reading (it is then only used to
        open a file in it), else it is opened for reading, as a change needs."""
        parts = _parts(self.rel(real))
        search = _search_flag()
        fd = self._folder_fd(self.root, doing)  # checked to be the root (fd_path)
        try:
            for i, part in enumerate(parts):
                last = i == len(parts) - 1
                access = os.O_RDONLY if last and not reading else (search or os.O_RDONLY)
                try:
                    nxt = os.open(part, access | _O_DIRECTORY | _O_NOFOLLOW | os.O_NONBLOCK,
                                  dir_fd=fd)
                except FileNotFoundError:
                    raise _not_found() from None
                except PermissionError:
                    if not search and (reading or not last):
                        raise _not_listable() from None
                    raise _denied(doing) from None
                except OSError as exc:
                    if exc.errno not in (errno.ELOOP, errno.ENOTDIR):
                        raise
                    try:
                        is_link = stat.S_ISLNK(os.stat(part, dir_fd=fd,
                                                       follow_symlinks=False).st_mode)
                    except OSError:
                        is_link = False
                    if is_link:
                        target = os.path.realpath(os.path.join(self.root, *parts[:i + 1]))
                        raise (_through_link() if self._within(target) else self._outside()) \
                            from None
                    raise FilesError(400, "not_a_folder", "That is a file, not a folder.") \
                        from None
                os.close(fd)
                fd = nxt
            return fd
        except BaseException:
            os.close(fd)
            raise

    def _file_fd(self, real, doing):
        """A descriptor of the regular file at real (every link resolved). Opened relative to a
        checked descriptor of its folder, never by its full path: anything but a regular file
        (a device, a FIFO) is refused before it is opened, because opening some devices already
        does something."""
        folder, name = os.path.split(real)
        if real == self.root or not name:
            raise FilesError(400, "not_a_file", "Only files can be opened.")
        dfd = self._exact_folder_fd(folder, doing, reading=True)
        try:
            try:
                before = os.stat(name, dir_fd=dfd, follow_symlinks=False)
            except FileNotFoundError:
                raise _not_found() from None
            except PermissionError:
                raise _denied(doing) from None
            if stat.S_ISLNK(before.st_mode):
                raise self._outside()  # real has every link resolved: this one appeared since
            if not stat.S_ISREG(before.st_mode):
                raise FilesError(400, "not_a_file", "Only files can be opened.")
            try:
                fd = _open_regular_at(dfd, name)
            except FileNotFoundError:
                raise _not_found() from None
            except PermissionError:
                raise _denied(doing) from None
            except OSError as exc:
                if exc.errno == errno.ELOOP:
                    raise self._outside() from None
                raise
        finally:
            os.close(dfd)
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or (st.st_dev, st.st_ino) != (before.st_dev,
                                                                       before.st_ino):
            os.close(fd)
            raise FilesError(409, "changed", "The file changed while it was opened.")
        return fd, st

    # ---- reading

    def _kind(self, folder, name, st):
        """(type, stat, link_to) of the entry name in folder (lstat st). A link inside the root
        takes its target's type and stat, so a folder link opens; link_to is the target's path
        relative to the root, None for anything else (or a link that points outside)."""
        link_to = None
        if stat.S_ISLNK(st.st_mode):
            real = os.path.realpath(os.path.join(folder, name))
            if not self._within(real):
                return "link", st, None
            try:
                st = os.stat(real)
            except OSError:
                return "link", st, None
            link_to = self.rel(real)
        if stat.S_ISDIR(st.st_mode):
            return "dir", st, link_to
        if stat.S_ISREG(st.st_mode):
            return "file", st, link_to
        return "other", st, link_to

    def listing(self, rel):
        real = self.inside(rel)
        dfd = self._folder_fd(real)
        try:
            folder = os.path.realpath(fd_path(dfd) or real)
            entries = []
            truncated = False
            start = time.monotonic()
            try:
                found = os.scandir(dfd)
            except PermissionError:
                raise _denied("open this folder") from None
            with found:
                for item in found:
                    now = time.monotonic()
                    if len(entries) >= MAX_LIST_ENTRIES or now - start > LIST_SECONDS:
                        truncated = True
                        break
                    name = item.name
                    try:
                        lst = os.stat(name, dir_fd=dfd, follow_symlinks=False)
                        if stat.S_ISLNK(lst.st_mode) and now - start >= LIST_LINK_SECONDS:
                            kind, st, link_to = "link", lst, None  # no time left to follow it
                        else:
                            kind, st, link_to = self._kind(folder, name, lst)
                    except OSError:
                        continue  # gone since it was read
                    entries.append({"name": name, "type": kind,
                                    "size": st.st_size if kind == "file" else 0,
                                    "mtime": st.st_mtime, "link": stat.S_ISLNK(lst.st_mode),
                                    "link_to": link_to, "hidden": name.startswith(".")})
        finally:
            os.close(dfd)
        entries.sort(key=lambda e: (e["type"] != "dir", e["name"].lower(), e["name"]))
        return {"path": self.rel(folder), "entries": entries, "root_name": self.root_name(),
                "fold_case": _folds_case(dfd_path=folder), "truncated": truncated}

    def root_name(self):
        """The root's own name for the path bar ("/" for the whole disk): never its full
        path, so nothing absolute reaches the browser."""
        return os.path.basename(self.root.rstrip(os.sep)) or os.sep

    def open_download(self, rel):
        """(binary file object, size, name) of a regular file inside the root."""
        real = self.inside(rel)
        try:
            fd, st = self._file_fd(real, "read this file")
        except FilesError as exc:
            if exc.code in ("not_a_file", "not_a_folder"):
                raise FilesError(400, "not_a_file", "Only files can be downloaded.") from None
            raise
        parts = _parts(rel)
        name = parts[-1] if parts else os.path.basename(real)
        try:
            pseudo = _system_file(real, st)
        except BaseException:
            os.close(fd)
            raise
        if not pseudo:
            return os.fdopen(fd, "rb"), st.st_size, name
        try:
            data = _read_unsized(fd, MAX_UNSIZED_DOWNLOAD)
        finally:
            os.close(fd)
        if len(data) > MAX_UNSIZED_DOWNLOAD:
            raise FilesError(413, "too_large", "This file doesn't say how big it is and is over "
                                               "16 MB, so it can't be downloaded here.")
        return io.BytesIO(data), len(data), name

    # ---- changing

    def _parent_fd(self, rel_folder, doing):
        return self._exact_folder_fd(self.unlinked(rel_folder), doing)

    def mkdir(self, rel, name):
        check_name(name)
        dfd = self._parent_fd(rel, "create a folder here")
        try:
            os.mkdir(name, dir_fd=dfd)
        except FileExistsError:
            raise FilesError(409, "exists", "Something with that name is already there.") \
                from None
        except PermissionError:
            raise _denied("create a folder here") from None
        finally:
            os.close(dfd)

    def rename(self, rel, new_name):
        folder, name = self.entry(rel)
        check_name(new_name)
        dfd = self._exact_folder_fd(folder, "rename this")
        try:
            if not _lexists_at(dfd, name):
                raise _not_found()
            if new_name != name and _lexists_at(dfd, new_name) and \
                    not _same_entry(dfd, name, new_name):  # a case-only change on macOS
                raise FilesError(409, "exists", "Something with that name is already there.")
            try:
                os.rename(name, new_name, src_dir_fd=dfd, dst_dir_fd=dfd)
            except PermissionError:
                raise _denied("rename this") from None
        finally:
            os.close(dfd)

    def delete(self, rel):
        folder, name = self.entry(rel)
        dfd = self._exact_folder_fd(folder, "delete this")
        try:
            try:
                _check_depth(dfd, name)  # all of it first, so a refusal deletes nothing
                _remove_at(dfd, name)
            except FileNotFoundError:
                raise _not_found() from None
            except PermissionError:
                raise _denied("delete this") from None
        finally:
            os.close(dfd)

    def _temp_at(self, dfd, mode=0o600):
        """(fd, name) of a new temp file in the folder dfd, never through a link, created with
        mode (less the umask): private unless it is a new file that gets the usual mode anyway."""
        for _ in range(16):
            name = ".sa-%s.tmp" % secrets.token_hex(8)
            try:
                fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW, mode,
                             dir_fd=dfd)
                return fd, name
            except FileExistsError:
                continue
            except PermissionError:
                raise _denied("write in this folder") from None
        raise FilesError(500, "internal", "Couldn't create a temporary file.")

    def _place(self, dfd, tmp, target, overwrite):
        """Moves the finished temp file into place: replacing only when asked (a link at target
        is replaced as a link, its target untouched)."""
        if overwrite:
            os.replace(tmp, target, src_dir_fd=dfd, dst_dir_fd=dfd)
            return
        try:
            # fails if target exists, with no window for a race
            os.link(tmp, target, src_dir_fd=dfd, dst_dir_fd=dfd, follow_symlinks=False)
        except FileExistsError:
            raise FilesError(409, "exists", "A file with that name is already there.") from None
        except (OSError, NotImplementedError):
            if _lexists_at(dfd, target):
                raise FilesError(409, "exists", "A file with that name is already there.") \
                    from None
            os.replace(tmp, target, src_dir_fd=dfd, dst_dir_fd=dfd)
            return
        os.unlink(tmp, dir_fd=dfd)

    def _write_into(self, dfd, target, old, write, overwrite):
        """Writes a temp file with write(file), then places it at target. old is the stat of
        the regular file being replaced (or None): its permission bits are kept, never
        setuid, setgid or sticky, and when running as root its owner and group too. The temp
        file replacing one is created private (0600) and gets the old file's owner and mode
        before anything is written, so its content is never readable by more than the old
        file's was; a new file is created with the usual mode (0666 less the umask)."""
        fd, tmp = self._temp_at(dfd, 0o666 if old is None else 0o600)
        try:
            with os.fdopen(fd, "wb") as f:
                if old is not None:
                    if os.geteuid() == 0:  # before fchmod: a chown clears setuid anyway
                        os.fchown(f.fileno(), old.st_uid, old.st_gid)
                    os.fchmod(f.fileno(), stat.S_IMODE(old.st_mode) & 0o777)
                write(f)
                f.flush()
                os.fsync(f.fileno())
            self._place(dfd, tmp, target, overwrite)
        except BaseException:
            _unlink_quietly(tmp, dfd)
            raise

    def upload(self, rel, name, length, read, overwrite):
        """Streams length bytes from read(n) into rel/name. read returns b"" when the sender
        stops; a short body is refused and leaves nothing behind."""
        check_name(name)
        dfd = self._parent_fd(rel, "write in this folder")
        try:
            try:
                st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
            except FileNotFoundError:
                st = None
            if st is not None:
                if stat.S_ISDIR(st.st_mode):
                    raise FilesError(409, "is_folder",
                                     "A folder with that name is already there.")
                if not overwrite:
                    raise FilesError(409, "exists", "A file with that name is already there.")
                if stat.S_ISREG(st.st_mode):
                    _writable_or_refuse(dfd, name, "replace this file")
            if os.fstatvfs(dfd).f_bavail * os.fstatvfs(dfd).f_frsize < length:
                raise FilesError(507, "no_space", "There isn't enough free space for this file.")

            def write(f):
                left = length
                while left > 0:
                    chunk = read(min(left, CHUNK))
                    if not chunk:
                        raise FilesError(400, "cut_short", "The upload was cut short.")
                    f.write(chunk)
                    left -= len(chunk)
            old = st if st is not None and stat.S_ISREG(st.st_mode) else None
            self._write_into(dfd, name, old, write, overwrite)
        finally:
            os.close(dfd)

    # ---- new file, move, copy, properties

    def new_file(self, rel, name):
        """An empty file rel/name; never through a link, never over anything."""
        check_name(name)
        dfd = self._parent_fd(rel, "create a file here")
        try:
            try:
                fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW, 0o666,
                             dir_fd=dfd)
            except FileExistsError:
                raise _exists() from None
            except PermissionError:
                raise _denied("create a file here") from None
            os.close(fd)
        finally:
            os.close(dfd)

    def _source(self, rel, doing):
        """(folder fd, name, lstat) of the entry rel itself (a link is not followed)."""
        folder, name = self.entry(rel)
        sfd = self._exact_folder_fd(folder, doing)
        try:
            st = os.stat(name, dir_fd=sfd, follow_symlinks=False)
        except FileNotFoundError:
            os.close(sfd)
            raise _not_found() from None
        except BaseException:
            os.close(sfd)
            raise
        return sfd, name, st

    def _into_itself(self, sfd, name, st, dfd):
        """True when the folder name (in sfd) is the folder dfd or holds it. By identity
        (device and inode), walking up from dfd through "..", never by spelling: on a disk
        that ignores case or Unicode form, "Docs" and "docs" are the same folder."""
        if not stat.S_ISDIR(st.st_mode):
            return False
        target = (st.st_dev, st.st_ino)
        here = os.fstat(dfd)
        if (here.st_dev, here.st_ino) == target:
            return True
        # Up the destination's real path to the root, comparing identities. stat needs only
        # search permission on the way, which reaching dfd already proved (opening ".." would
        # need every folder above to be readable).
        where = fd_path(dfd)
        if where is None or not self._within(where):
            return True  # can't tell: refuse
        while where != self.root and len(where) > len(self.root):
            where = os.path.dirname(where)
            try:
                up = os.stat(where, follow_symlinks=False)
            except OSError:
                return True
            if (up.st_dev, up.st_ino) == target:
                return True
        return False

    def move(self, rel, to, name, activity=None):
        """Moves the entry rel into the folder to, as name (default: its own). Never
        replaces; a folder never goes into itself; another disk is refused."""
        sfd, sname, st = self._source(rel, "move this")
        try:
            name = check_name(name or sname)
            dfd = self._parent_fd(to, "move into this folder")
            try:
                same = os.fstat(sfd)[1:3] == os.fstat(dfd)[1:3]  # (ino, dev)
                if same and name == sname:
                    return
                if self._into_itself(sfd, sname, st, dfd):
                    raise _into_itself()
                case_only = same and _lexists_at(dfd, name) and _same_entry(dfd, sname, name)
                if _lexists_at(dfd, name) and not case_only:
                    raise _exists()
                try:
                    if case_only or stat.S_ISDIR(st.st_mode) or not _move_by_link(sfd, sname,
                                                                                    dfd, name):
                        # a folder (or a disk without hard links): a check, then the act
                        os.rename(sname, name, src_dir_fd=sfd, dst_dir_fd=dfd)
                except PermissionError:
                    raise _denied("move this") from None
                except OSError as exc:
                    if exc.errno == errno.EXDEV:
                        raise FilesError(400, "other_disk", "That folder is on another disk, so "
                                         "it can't be moved there. Copy it, then delete the "
                                         "original.") from None
                    raise
            finally:
                os.close(dfd)
        finally:
            os.close(sfd)

    def copy(self, rel, to, name, activity=None):
        """Copies the entry rel (a file, a folder with everything in it, or a link as a link)
        into the folder to, as name. Never replaces. Built under a temporary name and put in
        place at the end, so a failed copy leaves nothing behind. Running as root, a file with
        other names (hard links) is refused at the top (409 hard_link) and left out inside: it
        could be a system file linked into a user's folder, which a copy would turn into an
        ordinary file with one name. -> {hard_links}: how many were left out"""
        activity = activity or (lambda: None)
        if not _COPYING.acquire(blocking=False):
            raise FilesError(409, "busy", "Another copy is still running. Try again when it "
                                          "has finished.")
        try:
            return self._copy(rel, to, name, activity)
        finally:
            _COPYING.release()

    def _copy(self, rel, to, name, activity):
        sfd, sname, st = self._source(rel, "copy this")
        try:
            name = check_name(name or sname)
            kind = stat.S_IFMT(st.st_mode)
            if kind not in (stat.S_IFREG, stat.S_IFDIR, stat.S_IFLNK):
                raise FilesError(400, "not_a_file", "Only files, folders and links can be "
                                                    "copied.")
            if kind != stat.S_IFLNK and _fs_type(st.st_dev) in PSEUDO_FS:
                raise _no_system_copy()
            dfd = self._parent_fd(to, "copy into this folder")
            try:
                if self._into_itself(sfd, sname, st, dfd):
                    raise _into_itself()
                if _lexists_at(dfd, name):
                    raise _exists()
                if kind == stat.S_IFLNK:
                    try:
                        os.symlink(os.readlink(sname, dir_fd=sfd), name, dir_fd=dfd)
                    except FileExistsError:
                        raise _exists() from None
                    except PermissionError:
                        raise _denied("copy into this folder") from None
                    return {"hard_links": 0}
                if kind == stat.S_IFDIR:
                    try:
                        _check_depth(sfd, sname)
                    except PermissionError:
                        raise _denied("read everything in this folder") from None
                    items, need, partial = _tree_count(
                        sfd, sname, time.monotonic() + COPY_COUNT_SECONDS, MAX_COPY_ENTRIES)
                    if partial:
                        raise FilesError(400, "too_many", "This folder holds too much to copy "
                                         "here (over %d items, or unreadable parts). Copy it in "
                                         "parts, or use the terminal." % MAX_COPY_ENTRIES)
                else:
                    need = st.st_size
                vfs = os.fstatvfs(dfd)
                if vfs.f_bavail * vfs.f_frsize < need:
                    raise FilesError(507, "no_space", "There isn't enough free space for the "
                                                      "copy.")
                return self._copy_in(sfd, sname, kind, dfd, name, activity)
            finally:
                os.close(dfd)
        finally:
            os.close(sfd)

    def _copy_in(self, sfd, sname, kind, dfd, name, activity):
        tmp = ".sa-%s.tmp" % secrets.token_hex(8)
        counts = {"hard_links": 0}
        try:
            if kind == stat.S_IFREG:
                try:
                    _copy_file_at(sfd, sname, dfd, tmp)
                except _HardLink:
                    raise _hard_link_refused() from None
                activity()
                self._place(dfd, tmp, name, False)
                return counts
            os.mkdir(tmp, 0o700, dir_fd=dfd)
            modes = []  # (names from tmp, mode): set only once everything is copied
            _copy_tree(sfd, sname, dfd, tmp, activity, 0, modes, (), counts)
            for parts, mode in modes:  # deepest first: each folder is added after its contents
                _chmod_at(dfd, (tmp,) + parts, mode)
            if _lexists_at(dfd, name):  # a check, then the act: rename would replace an
                raise _exists()         # empty folder that appeared in between
            os.rename(tmp, name, src_dir_fd=dfd, dst_dir_fd=dfd)
            return counts
        except PermissionError:
            _remove_own(dfd, tmp)
            raise _denied("copy into this folder") from None
        except BaseException:
            _remove_own(dfd, tmp)
            raise

    def info(self, rel):
        """Properties of one entry. A link that points outside the root never reveals its
        target. A folder's size and item count stop at MAX_COUNT_ENTRIES or COUNT_SECONDS."""
        if not _parts(rel):
            dfd = self._folder_fd(self.inside(""))
            try:
                st = os.fstat(dfd)
                return self._info_of("", "", "dir", st, None, dfd, None,
                                     fd_path(dfd) or self.root)
            finally:
                os.close(dfd)
        sfd, name, lst = self._source(rel, "read this")
        try:
            where = os.path.join(fd_path(sfd) or "", name)
            kind, st, link_inside = "other", lst, None
            if stat.S_ISLNK(lst.st_mode):
                kind = "link"
                real = os.path.realpath(where)
                if self._within(real):
                    link_inside = self.rel(real)
                    try:
                        # real has every link resolved; lstat, so a link swapped in since
                        # is described as itself, never followed outside
                        st = os.lstat(real)
                    except OSError:
                        st = lst
            elif stat.S_ISDIR(lst.st_mode):
                kind = "dir"
            elif stat.S_ISREG(lst.st_mode):
                kind = "file"
            return self._info_of(name, self.rel(where), kind, st, link_inside, sfd,
                                 name if kind == "dir" else None, where)
        finally:
            os.close(sfd)

    def _info_of(self, name, path, kind, st, link_inside, dfd, count_name, real):
        hide = kind == "link" and link_inside is None  # not even the length of the target
        out = {"name": name, "path": path, "type": kind,
               "size": st.st_size if kind != "dir" and not hide else 0,
               "items": None, "partial": False,
               "mtime": st.st_mtime, "ctime": st.st_ctime,
               "created": getattr(st, "st_birthtime", None),
               "mode": stat.filemode(st.st_mode)[1:], "mode_octal": "%04o" % stat.S_IMODE(
                   st.st_mode), "owner": _owner(st.st_uid), "group": _group(st.st_gid),
               "attributes": None, "link_inside": link_inside, "system": False}
        # A system file (is_system_path, or on /proc or /sys): the web app asks before changing it.
        out["system"] = is_system_path(real) or _fs_type(st.st_dev) in PSEUDO_FS
        if kind == "dir":
            deadline = time.monotonic() + COUNT_SECONDS
            if count_name is None:  # the top folder: count what dfd itself holds
                items, size, partial = _tree_count_fd(dfd, deadline, None)
            else:
                items, size, partial = _tree_count(dfd, count_name, deadline)
            out.update(items=items, size=size, partial=partial)
        return out

    # ---- search

    def search(self, rel, q, content, cancel=None):
        """Entries below the folder rel whose name matches q (case-insensitive; * and ? are
        wildcards, otherwise any part of the name) and, with content, regular text files that
        hold q. Never follows a link. Crosses onto another disk mounted below only when the mount
        table lists it with a local type (LOCAL_FS); a device the table doesn't list is part of
        its parent's disk (a btrfs subvolume, a ZFS snapshot) and is treated as the parent; with
        no readable mount table nothing is crossed. Never goes into CONTAINER_TREES (unless it
        starts inside one). What is left out is counted in skipped. Contents are read on the
        start disk (unless it is /proc or /sys), on disks entered by type, and on unlisted
        devices whose parent's are read; never elsewhere.
        Stops at MAX_SEARCH_RESULTS results or after
        SEARCH_SECONDS, goes at most MAX_SEARCH_DEPTH folders down, reads at most
        MAX_SEARCH_FOLDER_ENTRIES of one folder, and stops when cancel (an Event) is set."""
        match = _name_matcher(q)
        needle = _fold(q) if content else None
        real = self.inside(rel)
        dfd = self._folder_fd(real, "search this folder")
        results = []
        stop = {"reason": None, "partial": False, "skipped": 0}
        deadline = time.monotonic() + SEARCH_SECONDS
        try:
            folder = os.path.realpath(fd_path(dfd) or real)
            start_dev = os.fstat(dfd).st_dev
            table = None  # the mount table, read when the walk first meets another disk
            # reading a /proc or /sys file can do something: there, names only
            start_reads = needle is not None and _fs_type(start_dev) not in PSEUDO_FS

            def over():
                if stop["reason"] is not None:
                    return True
                if cancel is not None and cancel.is_set():
                    stop["reason"] = "cancelled"
                elif len(results) >= MAX_SEARCH_RESULTS:
                    stop["reason"] = "limit"
                elif time.monotonic() > deadline:
                    stop["reason"] = "time"
                return stop["reason"] is not None

            def names_in(fd):
                """The folder's names, sorted; None once the search must stop. Reads at most
                MAX_SEARCH_FOLDER_ENTRIES, checking the clock as it goes."""
                names = []
                try:
                    with os.scandir(fd) as found:
                        for entry in found:
                            names.append(entry.name)
                            if len(names) % 256 == 0 and over():
                                return None
                            if len(names) >= MAX_SEARCH_FOLDER_ENTRIES:
                                stop["partial"] = True
                                break
                except OSError:
                    return []  # unreadable: skipped
                names.sort(key=lambda n: (n.lower(), n))
                return names

            inside = [top for top in CONTAINER_TREES if _under(folder, top)]
            table_read = False

            def entry_rule(path, dev, here_dev, reads):
                """None to leave the folder at path out, else whether its contents are read."""
                nonlocal table, table_read
                if not inside and any(_under(path, top) for top in CONTAINER_TREES):
                    return None
                if dev == here_dev:
                    return reads
                if not table_read:
                    table, table_read = _mount_table(), True
                if table is None:
                    return None  # can't tell what it is: never cross
                if dev not in table:
                    # Linux lists every mount, so this is a subvolume or snapshot of the
                    # parent's disk; macOS lists only local disks, so a share or a stick
                    return reads if _unlisted_is_parent() else None
                return (needle is not None) if table[dev] in LOCAL_FS else None

            def walk(fd, here, here_dev, depth, reads):
                names = names_in(fd)
                if names is None:
                    return
                folders = []
                for name in names:
                    if over():
                        return
                    try:
                        lst = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    except OSError:
                        continue
                    hit, line, snippet = match(name), None, None
                    if reads and stat.S_ISREG(lst.st_mode) and \
                            0 < lst.st_size <= MAX_SEARCH_FILE_BYTES:
                        found = _find_in_file(fd, name, needle)
                        if found is not None:
                            hit, (line, snippet) = True, found
                    if hit:
                        kind, st, link_to = self._kind(here, name, lst)
                        below = os.path.relpath(os.path.join(here, name), folder)
                        results.append({"path": self.rel(os.path.join(here, name)), "kind": kind,
                                        "size": st.st_size if kind == "file" else 0,
                                        "mtime": st.st_mtime, "line": line,
                                        "snippet": snippet, "link": stat.S_ISLNK(lst.st_mode),
                                        "link_to": link_to,
                                        "hidden": any(part.startswith(".")
                                                      for part in below.split(os.sep))})
                    if stat.S_ISDIR(lst.st_mode):
                        rule = entry_rule(os.path.join(here, name), lst.st_dev, here_dev, reads)
                        if rule is None:
                            stop["skipped"] += 1
                        else:
                            folders.append((name, lst.st_dev, rule))
                if depth >= MAX_SEARCH_DEPTH:
                    return
                for name, dev, sub_reads in folders:
                    if over():
                        return
                    try:
                        sub = os.open(name, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW |
                                      os.O_NONBLOCK, dir_fd=fd)
                    except OSError:
                        continue
                    try:
                        if os.fstat(sub).st_dev == dev:  # still what was checked
                            walk(sub, os.path.join(here, name), dev, depth + 1, sub_reads)
                    finally:
                        os.close(sub)

            walk(dfd, folder, start_dev, 0, start_reads)
        finally:
            os.close(dfd)
        reason = stop["reason"] or ("limit" if stop["partial"] else None)
        return {"results": results, "truncated": reason is not None, "reason": reason,
                "skipped": stop["skipped"]}

    # ---- permissions and owner

    def chmod(self, rel, mode, recursive):
        """Sets the permission bits of the entry rel (and, with recursive, of every file and
        folder in it). mode is 3-4 octal digits whose special bits (setuid, setgid, sticky)
        must be the entry's own: they are never changed here. A link is refused at the top and
        skipped inside, never followed. Running as root, a file with other names (hard links)
        is refused at the top and skipped inside: it could be a system file linked into a
        user's folder. -> {changed, skipped, hard_links}"""
        new = _parse_mode(mode)
        sfd, name, st = self._source(rel, "change its permissions")
        try:
            _changeable(st)
            if stat.S_IMODE(st.st_mode) & 0o7000 != new & 0o7000:
                raise FilesError(400, "special_bits", "Setuid, setgid and sticky can't be changed "
                                                      "here; keep them as they are.")
            perm = new & 0o777

            def mode_for(cur, top):
                """The top item and folders get perm exactly; a file inside gets its read and
                write bits, and its execute bits only if it had any (like chmod's X)."""
                if top or stat.S_ISDIR(cur) or cur & 0o111:
                    bits = perm
                else:
                    bits = perm & 0o666
                return (cur & 0o7000) | bits
            return _change_tree(
                sfd, name, st, recursive,
                lambda fd, cur, top: _fd_apply(fd, os.fchmod, os.chmod, mode_for(cur, top)),
                lambda dfd, n, cur, top: _chmod_entry(dfd, n, mode_for(cur, top)),
                "change its permissions")
        finally:
            os.close(sfd)

    def chown(self, rel, owner, group, recursive):
        """Gives the entry rel (and, with recursive, everything in it) to owner and/or group
        (names, or numbers; "" keeps it). Root only. Links and hard links as chmod.
        -> {changed, skipped, hard_links}"""
        if os.geteuid() != 0:
            raise FilesError(403, "not_elevated", CHOWN_NOT_ELEVATED_TEXT)
        uid, gid = owner_ids(owner, group)
        sfd, name, st = self._source(rel, "change its owner")
        try:
            _changeable(st)
            return _change_tree(
                sfd, name, st, recursive,
                lambda fd, cur, top: _fd_apply(fd, os.fchown, os.chown, uid, gid),
                lambda dfd, n, cur, top: os.chown(n, uid, gid, dir_fd=dfd,
                                                  follow_symlinks=False),
                "change its owner")
        finally:
            os.close(sfd)

    # ---- text (the editor)

    def read_text(self, rel):
        real = self.inside(rel)
        fd, st = self._file_fd(real, "read this file")
        with os.fdopen(fd, "rb") as f:
            if _system_file(real, st):
                data = _read_unsized(fd, MAX_TEXT_BYTES)
            else:
                if st.st_size > MAX_TEXT_BYTES:
                    raise FilesError(413, "too_large", "Files over 1 MB can't be edited here.")
                data = f.read(MAX_TEXT_BYTES + 1)
        if len(data) > MAX_TEXT_BYTES:
            raise FilesError(413, "too_large", "Files over 1 MB can't be edited here.")
        try:
            if b"\x00" in data:
                raise ValueError
            text = data.decode("utf-8")
        except ValueError:
            raise FilesError(415, "not_text", "This isn't a UTF-8 text file, so it can't be "
                                              "edited here.") from None
        return {"text": text, "mtime_ns": str(st.st_mtime_ns), "size": st.st_size,
                "file_id": _file_id(st)}

    def write_text(self, rel, text, expect):
        """Saves text at rel. expect {mtime_ns, size, file_id} must match the file on disk (else 409
        changed); None saves anyway (a new file, or "Overwrite"). Keeps the file's mode. Never
        saves through a link (400 is_link).
        mtime_ns travels as a string of digits: as a JSON number it would lose its last digits
        in a browser (above 2**53)."""
        if not isinstance(text, str):
            raise FilesError(400, "bad_request", "Send the text as a string.")
        data = text.encode("utf-8", "surrogatepass")
        if len(data) > MAX_TEXT_BYTES:
            raise FilesError(413, "too_large", "Files over 1 MB can't be saved here.")
        folder, name = self.entry(rel)
        dfd = self._exact_folder_fd(folder, "write in this folder")
        try:
            try:
                st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
            except FileNotFoundError:
                st = None
            if st is not None and stat.S_ISLNK(st.st_mode):
                # never saved through: a local user's link could point at a system file
                raise FilesError(400, "is_link", "This is a link. Open the file it points to "
                                                 "and save that instead.")
            if st is not None and not stat.S_ISREG(st.st_mode):
                raise FilesError(400, "not_a_file", "Only files can be saved.")
            if st is not None:
                _writable_or_refuse(dfd, name, "change this file")
            if expect is not None:
                if not isinstance(expect, dict) or st is None or \
                        str(expect.get("mtime_ns")) != str(st.st_mtime_ns) or \
                        expect.get("size") != st.st_size or \
                        ("file_id" in expect and expect["file_id"] != _file_id(st)):
                    raise FilesError(409, "changed",
                                     "The file changed on disk since it was opened.")
            self._write_into(dfd, name, st, lambda f: f.write(data), True)
            after = os.stat(name, dir_fd=dfd, follow_symlinks=False)
        finally:
            os.close(dfd)
        return {"mtime_ns": str(after.st_mtime_ns), "size": after.st_size,
                "file_id": _file_id(after)}


def _file_id(st):
    """Which file this is (its disk and inode), so a save never lands on another file put at the
    name with the same size and time."""
    return f"{st.st_dev}:{st.st_ino}"


class SearchSlots:
    """At most one running search per session (a new one tells the old one to stop) and at
    most limit sessions searching at once. A page that stops waiting cancels its search by the
    id it gave it, so a late cancel never stops a newer search."""

    def __init__(self, limit=None):
        self.limit = MAX_SEARCHES if limit is None else limit
        self._lock = threading.Lock()
        self._running = {}  # session -> (Event, id) of its current search

    def start(self, session, search_id=""):
        """The new search's cancel Event, or None when too many sessions are searching."""
        with self._lock:
            old = self._running.get(session)
            if old is None and len(self._running) >= self.limit:
                return None
            if old is not None:
                old[0].set()
            event = threading.Event()
            self._running[session] = (event, search_id)
            return event

    def cancel(self, session, search_id):
        with self._lock:
            now = self._running.get(session)
            if now is not None and now[1] == search_id:
                now[0].set()

    def done(self, session, event):
        with self._lock:
            now = self._running.get(session)
            if now is not None and now[0] is event:
                del self._running[session]


def _under(path, top):
    return path == top or path.startswith(top.rstrip("/") + "/")


def _unlisted_is_parent():
    """Whether a device missing from the mount table is part of its parent's disk: on Linux,
    where every mount is listed; never on macOS, where only local disks are."""
    return sys.platform.startswith("linux")


def _mount_table():
    """{st_dev: filesystem type} of the mounted disks: /proc/self/mountinfo on Linux (it has
    the device numbers), mount(8) on macOS, where only mount points of a type in LOCAL_FS are
    stat'ed to learn their device (a stat on a dead network or autofs mount can hang). None
    when the table can't be read; then no other disk is entered."""
    out = {}
    if sys.platform.startswith("linux"):
        try:
            with open("/proc/self/mountinfo", encoding="utf-8", errors="replace") as f:
                for line in f:
                    head, _, tail = line.partition(" - ")
                    fields = head.split()
                    if len(fields) > 4 and tail.split() and ":" in fields[2]:
                        major, minor = fields[2].split(":", 1)
                        out[os.makedev(int(major), int(minor))] = tail.split()[0]
        except (OSError, ValueError):
            return None
        return out or None  # readable but nothing in it: as unreadable, nothing is crossed
    try:
        import subprocess
        done = subprocess.run(["/sbin/mount"], capture_output=True, text=True, timeout=5,
                              check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    listing = done.stdout or ""
    if done.returncode != 0 or not listing.strip():
        return None  # an empty table would make every disk look unmounted
    for line in listing.splitlines():
        # "/dev/disk3s5 on /System/Volumes/Data (apfs, local, journaled)"
        head, sep, rest = line.rpartition(" (")
        where = head.partition(" on ")[2]
        kind = rest.split(",")[0].strip(" )")
        if not sep or not where or kind not in LOCAL_FS:
            continue
        try:
            out[os.stat(where).st_dev] = kind
        except OSError:
            continue
    return out

CHOWN_NOT_ELEVATED_TEXT = ("Changing the owner needs administrator rights. Start SimpleAdmin with "
                           "sudo.")


def _fold(text):
    return unicodedata.normalize("NFC", text).casefold()


def _name_matcher(q):
    """match(name) for a search: case-insensitive, * and ? wildcards over the whole name,
    otherwise any part of it."""
    if not isinstance(q, str) or not q.strip() or len(q) > MAX_SEARCH_QUERY or \
            any(ord(ch) < 32 or ord(ch) == 127 for ch in q):
        raise FilesError(400, "bad_request", "Type what to look for: up to %d characters on one "
                                             "line." % MAX_SEARCH_QUERY)
    want = _fold(q)
    if "*" in want or "?" in want:
        while "**" in want:
            want = want.replace("**", "*")
        return lambda name: glob_match(want, _fold(name))
    return lambda name: want in _fold(name)


def glob_match(pattern, name):
    """True when name matches pattern as a whole, with * (any run) and ? (any one character)
    and nothing else special. Two pointers, going back only to the last *: at most
    len(pattern) * len(name) steps, never the exponential backtracking of a regex."""
    p = n = 0
    star, mark = -1, 0
    while n < len(name):
        if p < len(pattern) and pattern[p] == "*":
            star, mark = p, n
            p += 1
        elif p < len(pattern) and (pattern[p] == "?" or pattern[p] == name[n]):
            p += 1
            n += 1
        elif star >= 0:
            p, mark = star + 1, mark + 1
            n = mark
        else:
            return False
    while p < len(pattern) and pattern[p] == "*":
        p += 1
    return p == len(pattern)


def _find_in_file(dfd, name, needle):
    """(line number, snippet) of the first line of the regular file name (in dfd) that holds
    needle (folded), or None: also for a file that isn't text (a NUL in its first 8 KiB) or
    can't be read. Never through a link, never anything but a regular file."""
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | _O_NOFOLLOW, dir_fd=dfd)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_SEARCH_FILE_BYTES:
            return None
        chunks, total = [], 0
        while total <= MAX_SEARCH_FILE_BYTES:
            chunk = os.read(fd, CHUNK)
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
    except OSError:
        return None
    finally:
        os.close(fd)
    data = b"".join(chunks)
    if total > MAX_SEARCH_FILE_BYTES or b"\x00" in data[:8192]:
        return None
    for number, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
        line = line.strip()
        folded = _fold(line)
        at = folded.find(needle)
        if at < 0:
            continue
        if len(line) <= SNIPPET_CHARS:
            return number, line
        if len(folded) != len(line):  # folding changed the length (ß -> ss): the place is near
            at = at * len(line) // max(len(folded), 1)
        start = max(0, min(at - SNIPPET_CHARS // 3, len(line) - SNIPPET_CHARS))
        return number, line[start:start + SNIPPET_CHARS]
    return None


def is_system_path(real):
    """True for a real path whose permissions or owner matter to the system as a whole: in
    SYSTEM_TREES, or one of SYSTEM_FOLDERS itself. The web app asks before changing one."""
    real = real.rstrip("/") or "/"
    return real in SYSTEM_FOLDERS or any(real == top or real.startswith(top + "/")
                                         for top in SYSTEM_TREES)


def _parse_mode(mode):
    if not isinstance(mode, str) or not re.fullmatch(r"[0-7]{3,4}", mode):
        raise FilesError(400, "bad_mode", "Give the permissions as 3 or 4 octal digits, such as "
                                          "0644.")
    return int(mode, 8)


def owner_ids(owner, group):
    """(uid, gid) for chown from user and group names (or numbers); "" keeps that one (-1)."""
    for value in (owner, group):
        if not isinstance(value, str) or len(value) > 256 or \
                any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
            raise FilesError(400, "bad_request", "Send owner and group as names.")
    if not owner and not group:
        raise FilesError(400, "bad_request", "Give an owner, a group or both.")
    return (_id_of(owner, pwd.getpwnam, "pw_uid", "unknown_user", "user"),
            _id_of(group, grp.getgrnam, "gr_gid", "unknown_group", "group"))


def _id_of(name, lookup, field, code, word):
    if not name:
        return -1
    try:
        return getattr(lookup(name), field)
    except KeyError:
        if name.isdigit() and name.isascii() and int(name) < 2 ** 32 - 1:
            return int(name)  # a number with no name, as chown takes it
        raise FilesError(400, code, "There's no %s with that name on this computer." % word) \
            from None


def _changeable(st):
    if stat.S_ISLNK(st.st_mode):
        raise FilesError(400, "is_link", "A link's own permissions and owner aren't changed "
                                         "here. Change what it points to instead.")
    if not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)):
        raise FilesError(400, "not_a_file", "Only files and folders can be changed here.")


def _chmod_entry(dfd, name, mode):
    """chmod of the entry name in dfd itself, never through a link: fchmodat without following
    (macOS), or on Linux, which has no such call, through an O_PATH descriptor of it."""
    if os.chmod in os.supports_follow_symlinks:
        os.chmod(name, mode, dir_fd=dfd, follow_symlinks=False)
        return
    o_path = getattr(os, "O_PATH", None)
    if o_path is None:
        raise FilesError(500, "not_supported", "This system can't change permissions safely.")
    fd = os.open(name, o_path | _O_NOFOLLOW, dir_fd=dfd)
    try:
        if stat.S_ISLNK(os.fstat(fd).st_mode):
            raise FilesError(409, "changed", "It changed while this was being done.")
        os.chmod("/proc/self/fd/%d" % fd, mode)  # the open object, not a name that could change
    finally:
        os.close(fd)


class _HardLink(Exception):
    """A regular file with other names, met while running as root."""


def _hard_link_refused():
    return FilesError(409, "hard_link", "This file has other names (hard links), so it may be "
                                        "a file elsewhere on the system. Running as root, "
                                        "SimpleAdmin doesn't change it; use the terminal if you "
                                        "are sure.")


def _fd_apply(fd, by_fd, by_path, *args):
    """fchmod/fchown on fd, or, for a Linux O_PATH descriptor (which those refuse), the same
    through /proc/self/fd: still the open object, never a name that could have changed."""
    try:
        by_fd(fd, *args)
    except OSError as exc:
        if exc.errno != errno.EBADF or not getattr(os, "O_PATH", 0):
            raise
        by_path("/proc/self/fd/%d" % fd, *args)


def _change_entry(dfd, name, mode, on_fd, on_entry, top):
    """Changes the file or folder name in dfd through a descriptor of it (Linux O_PATH, which
    needs no read permission, else a plain open without following links), so what is checked is
    what is changed. As root a regular file with st_nlink > 1 raises _HardLink. Where it can't
    be opened (macOS, a file its owner can't read) on_entry changes it by name, never through a
    link: only for someone not root, whom the kernel lets change only their own files."""
    o_path = getattr(os, "O_PATH", 0)
    flags = (o_path | _O_NOFOLLOW) if o_path else (os.O_RDONLY | os.O_NONBLOCK | _O_NOFOLLOW)
    root = os.geteuid() == 0
    try:
        fd = os.open(name, flags, dir_fd=dfd)
    except PermissionError:
        if root:
            raise
        on_entry(dfd, name, mode, top)
        return
    except OSError as exc:
        if exc.errno == errno.ELOOP:  # a link swapped in
            raise FilesError(409, "changed", "It changed while this was being done.") from None
        raise
    try:
        st = os.fstat(fd)
        if not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)):
            raise FilesError(409, "changed", "It changed while this was being done.")
        if root and stat.S_ISREG(st.st_mode) and st.st_nlink > 1:
            raise _HardLink()
        on_fd(fd, st.st_mode, top)
    finally:
        os.close(fd)


def _change_tree(dfd, name, st, recursive, on_fd, on_entry, doing):
    """Runs a permission or owner change on name in dfd (lstat st) and, with recursive, first on
    everything in it: on_fd(fd, mode, top) through a descriptor, on_entry(dfd, name, mode, top)
    by name where it can't be opened (never as root). A bigger tree than copy takes is refused
    before anything changes. Inside, links, special files, other disks, hard-linked files (as
    root) and anything that fails are skipped and counted; the walk goes on.
    -> {changed, skipped, hard_links}"""
    counts = {"changed": 0, "skipped": 0, "hard_links": 0}
    if recursive and stat.S_ISDIR(st.st_mode):
        deadline = time.monotonic() + COPY_COUNT_SECONDS
        seen, _, partial = _tree_count(dfd, name, deadline, MAX_COPY_ENTRIES)
        if partial and (seen >= MAX_COPY_ENTRIES or time.monotonic() > deadline):
            raise FilesError(400, "too_many", "This folder holds too much to change here (over "
                             "%d items). Change it in parts, or use the terminal."
                             % MAX_COPY_ENTRIES)
    try:
        if not (recursive and stat.S_ISDIR(st.st_mode)):
            _change_entry(dfd, name, st.st_mode, on_fd, on_entry, True)
            counts["changed"] += 1
        else:
            _change_folder(dfd, name, st, on_fd, on_entry, 0, counts, st.st_dev, True)
    except _HardLink:
        raise _hard_link_refused() from None
    except FileNotFoundError:
        raise _not_found() from None
    except PermissionError:
        raise _denied(doing) from None
    return counts


def _change_folder(dfd, name, st, on_fd, on_entry, depth, counts, dev, top=False):
    """A folder: its contents first, then itself through its open descriptor, so a mode that
    takes away the way in still reaches everything. One that can't be opened is changed by name
    first, which may open it (not as root: then nothing is changed by name, it is skipped)."""
    flags = os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | os.O_NONBLOCK
    try:
        cfd = os.open(name, flags, dir_fd=dfd)
    except PermissionError:
        if os.geteuid() == 0:
            if top:
                raise
            counts["skipped"] += 1
            return
        on_entry(dfd, name, st.st_mode, top)
        try:
            cfd = os.open(name, flags, dir_fd=dfd)
        except PermissionError:
            counts["changed"] += 1
            counts["skipped"] += 1  # what it holds
            return
    try:
        here = os.fstat(cfd)
        if here.st_dev != dev or not stat.S_ISDIR(here.st_mode):
            if top:
                raise FilesError(409, "changed", "It changed while this was being done.")
            counts["skipped"] += 1  # another disk mounted here meanwhile
            return
        if depth >= MAX_DELETE_DEPTH:
            counts["skipped"] += 1  # what it holds, too deep to reach
        else:
            try:
                children = os.listdir(cfd)
            except OSError:
                children = None
                counts["skipped"] += 1  # what it holds
            for child in children or ():
                _change_child(cfd, child, on_fd, on_entry, depth + 1, counts, dev)
        on_fd(cfd, here.st_mode, top)
    finally:
        os.close(cfd)
    counts["changed"] += 1


def _change_child(dfd, name, on_fd, on_entry, depth, counts, dev):
    """One entry inside a recursive change; whatever goes wrong is counted as skipped."""
    try:
        st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
    except FileNotFoundError:
        return
    except OSError:
        counts["skipped"] += 1
        return
    if not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)) or st.st_dev != dev:
        counts["skipped"] += 1  # a link (never followed), a device, a FIFO, another disk
        return
    try:
        if stat.S_ISDIR(st.st_mode):
            _change_folder(dfd, name, st, on_fd, on_entry, depth, counts, dev)
        else:
            _change_entry(dfd, name, st.st_mode, on_fd, on_entry, False)
            counts["changed"] += 1
    except _HardLink:
        counts["skipped"] += 1
        counts["hard_links"] += 1
    except FileNotFoundError:
        return
    except (OSError, FilesError):
        counts["skipped"] += 1


def _same_place(where, real):
    """Whether the path a descriptor reports (where) is real. macOS names it as the disk stores
    it, so there case and Unicode form may differ from what was asked for: on a disk that
    ignores them both spellings name the same entries, so no link can hide in the difference."""
    if where == real:
        return True
    return sys.platform == "darwin" and bool(where) and _fold(where) == _fold(real)


# macOS's O_SEARCH (sys/fcntl.h: O_EXEC | O_DIRECTORY), in the kernel since macOS 13 (Darwin 22).
# A Python built with an older SDK (such as python.org's 3.9) leaves os.O_SEARCH out anyway.
_DARWIN_O_SEARCH = 0x40000000 | 0x00100000
_darwin_search = []  # the value once found to work; a refusal or a passing error isn't kept


def _search_flag():
    """The open flag for a folder that is only passed through (needs no list permission):
    Linux O_PATH, macOS O_SEARCH (its known value when this Python leaves it out, on macOS 13 or
    later once the kernel has opened "/" with it as a folder); 0 where neither works, and then
    such folders are opened for reading. An error other than the kernel refusing the flag is
    raised, not taken as a refusal."""
    flag = getattr(os, "O_PATH", 0) or getattr(os, "O_SEARCH", 0)
    if flag or sys.platform != "darwin":
        return flag
    if _darwin_search:
        return _darwin_search[0]
    try:
        darwin = int(os.uname().release.split(".")[0])
    except (ValueError, IndexError):
        return 0
    if darwin < 22:  # older kernels ignore the O_EXEC bit, so a probe would pass without it
        return 0
    try:
        fd = os.open("/", _DARWIN_O_SEARCH | os.O_NOFOLLOW)
    except OSError as e:
        if e.errno in (errno.EINVAL, errno.ENOTSUP, errno.EOPNOTSUPP):
            return 0
        raise
    try:
        if not stat.S_ISDIR(os.fstat(fd).st_mode):
            return 0
    finally:
        os.close(fd)
    _darwin_search.append(_DARWIN_O_SEARCH)
    return _DARWIN_O_SEARCH


_search_flag.cache_clear = _darwin_search.clear  # for the tests


def _not_listable():
    return FilesError(403, "permission_denied", "This folder can be entered but not listed, and "
                                                "this Python can't open it any other way; "
                                                "SimpleAdmin needs to list it to reach the files "
                                                "below it. Start SimpleAdmin with sudo, or with a "
                                                "Python built for macOS 13 or later.")


def _through_link():
    return FilesError(409, "through_link", "That path goes through a link, or a folder on it "
                                           "was replaced by one. Open the folder again and "
                                           "retry.")


def _open_regular_at(dfd, name):
    """A read descriptor of the regular file name in dfd, never through a link. On Linux it is
    first opened with O_PATH (which opens nothing for real) and reopened only once it is
    confirmed a regular file, so a device swapped in meanwhile is never opened."""
    o_path = getattr(os, "O_PATH", 0)
    if not o_path:
        return os.open(name, os.O_RDONLY | os.O_NONBLOCK | _O_NOFOLLOW, dir_fd=dfd)
    pfd = os.open(name, o_path | _O_NOFOLLOW, dir_fd=dfd)
    try:
        if not stat.S_ISREG(os.fstat(pfd).st_mode):
            raise FilesError(409, "changed", "The file changed while it was opened.")
        return os.open("/proc/self/fd/%d" % pfd, os.O_RDONLY | os.O_NONBLOCK)
    finally:
        os.close(pfd)


def _same_entry(dfd, a, b):
    sa_, sb = (os.stat(n, dir_fd=dfd, follow_symlinks=False) for n in (a, b))
    return (sa_.st_dev, sa_.st_ino) == (sb.st_dev, sb.st_ino)


def _writable_or_refuse(dfd, name, doing):
    """The rename that replaces a file needs only the folder writable; honour the file's own
    write protection too (root may write anything, as it could with any editor)."""
    if os.geteuid() != 0 and not os.access(name, os.W_OK, dir_fd=dfd, follow_symlinks=False):
        raise _denied(doing)


def _lexists_at(dfd, name):
    try:
        os.stat(name, dir_fd=dfd, follow_symlinks=False)
        return True
    except FileNotFoundError:
        return False


def _folds_case(dfd_path):
    """Whether the disk holding dfd_path treats names that differ only in case as one (macOS
    APFS and HFS+ by default): the same folder under its name with the case swapped."""
    parent, last = os.path.split(dfd_path)
    other = last.swapcase()
    if not last or other == last:
        return _folds_case(parent) if parent and parent != dfd_path else False
    try:
        a, b = os.stat(dfd_path), os.stat(os.path.join(parent, other))
    except OSError:
        return False
    return (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)


def _check_depth(dfd, name, depth=0):
    """FilesError too_deep if the folder name in dfd nests deeper than MAX_DELETE_DEPTH."""
    st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
    if not stat.S_ISDIR(st.st_mode):
        return
    if depth >= MAX_DELETE_DEPTH:
        raise FilesError(400, "too_deep", "This folder is nested too deeply to delete here "
                                          "(more than %d levels); nothing was deleted."
                         % MAX_DELETE_DEPTH)
    cfd = os.open(name, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=dfd)
    try:
        with os.scandir(cfd) as found:  # the entry type mostly comes from the listing itself
            folders = [e.name for e in found if e.is_dir(follow_symlinks=False)]
        for child in folders:
            _check_depth(cfd, child, depth + 1)
    finally:
        os.close(cfd)


def _remove_at(dfd, name, depth=0):
    """Deletes name in the folder dfd: a link or file is unlinked (a link's target stays); a
    folder is emptied through its own descriptor, opened without following links."""
    st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
    if not stat.S_ISDIR(st.st_mode):
        os.unlink(name, dir_fd=dfd)
        return
    if depth >= MAX_DELETE_DEPTH:
        raise FilesError(400, "too_deep", "This folder is nested too deeply to delete here.")
    cfd = os.open(name, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=dfd)
    try:
        if not stat.S_ISDIR(os.fstat(cfd).st_mode):
            raise FilesError(409, "changed", "It changed while being deleted.")
        for child in os.listdir(cfd):
            _remove_at(cfd, child, depth + 1)
    finally:
        os.close(cfd)
    os.rmdir(name, dir_fd=dfd)


def _exists():
    return FilesError(409, "exists", "Something with that name is already there.")


def _into_itself():
    return FilesError(400, "into_itself", "A folder can't go inside itself.")


def _owner(uid):
    try:
        return pwd.getpwuid(uid).pw_name
    except KeyError:
        return str(uid)


def _group(gid):
    try:
        return grp.getgrgid(gid).gr_name
    except KeyError:
        return str(gid)


def _copy_file_at(sfd, sname, dfd, dname):
    """Copies the regular file sname (in sfd) to a new dname (in dfd): never through a link,
    never over anything. Keeps the permission bits (not setuid, setgid, sticky) and the
    modified time. As root a file with other names (st_nlink > 1) raises _HardLink before
    anything is made."""
    src = os.open(sname, os.O_RDONLY | os.O_NONBLOCK | _O_NOFOLLOW, dir_fd=sfd)
    try:
        st = os.fstat(src)
        if not stat.S_ISREG(st.st_mode):
            raise FilesError(409, "changed", "It changed while being copied.")
        if os.geteuid() == 0 and st.st_nlink > 1:
            raise _HardLink()
        if _fs_type(st.st_dev) in PSEUDO_FS:
            raise _no_system_copy()
        dst = os.open(dname, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW, 0o600,
                      dir_fd=dfd)
        try:
            while True:
                chunk = os.read(src, CHUNK)
                if not chunk:
                    break
                view = memoryview(chunk)
                while view:
                    view = view[os.write(dst, view):]
            os.fchmod(dst, stat.S_IMODE(st.st_mode) & 0o777)
            os.utime(dst, ns=(st.st_atime_ns, st.st_mtime_ns))
        finally:
            os.close(dst)
    finally:
        os.close(src)


def _copy_tree(sfd, sname, dfd, dname, activity, depth, modes, parts, counts):
    """Copies what the folder sname (in sfd) holds into the new, empty folder dname (in dfd),
    through descriptors opened without following links. Links are copied as links; devices,
    FIFOs and sockets are skipped; as root, files with other names (hard links) too, counted in
    counts["hard_links"]. Folders stay 0700 while copying (so a failure can always be
    cleaned up); their own permission bits go into modes as (parts, mode), set by the caller
    once everything is copied."""
    if depth >= MAX_DELETE_DEPTH:
        raise FilesError(400, "too_deep", "This folder is nested too deeply to copy here.")
    cfd = os.open(sname, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=sfd)
    try:
        tfd = os.open(dname, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=dfd)
        try:
            mode = os.fstat(cfd).st_mode
            for child in os.listdir(cfd):
                st = os.stat(child, dir_fd=cfd, follow_symlinks=False)
                if stat.S_ISLNK(st.st_mode):
                    os.symlink(os.readlink(child, dir_fd=cfd), child, dir_fd=tfd)
                elif stat.S_ISDIR(st.st_mode):
                    os.mkdir(child, 0o700, dir_fd=tfd)
                    _copy_tree(cfd, child, tfd, child, activity, depth + 1, modes,
                               parts + (child,), counts)
                elif stat.S_ISREG(st.st_mode):
                    try:
                        _copy_file_at(cfd, child, tfd, child)
                    except _HardLink:
                        counts["hard_links"] += 1
                        continue
                    activity()
            modes.append((parts, stat.S_IMODE(mode) & 0o777))
        finally:
            os.close(tfd)
    finally:
        os.close(cfd)


def _tree_count(dfd, name, deadline, limit=None):
    """(entries, bytes of regular files, partial) under the folder name in dfd, links not
    followed. Stops at limit entries (default MAX_COUNT_ENTRIES) or the deadline with partial
    True."""
    try:
        cfd = os.open(name, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=dfd)
    except PermissionError:
        return 0, 0, True  # can't look inside: say so rather than fail
    try:
        return _tree_count_fd(cfd, deadline, limit)
    finally:
        os.close(cfd)


def _tree_count_fd(cfd, deadline, limit=None, depth=0, seen=None):
    limit = MAX_COUNT_ENTRIES if limit is None else limit
    seen = seen if seen is not None else [0, 0]
    partial = False
    try:
        names = os.listdir(cfd)
    except PermissionError:
        return seen[0], seen[1], True
    for child in names:
        if (deadline is not None and (seen[0] >= limit
                                      or time.monotonic() > deadline)):
            return seen[0], seen[1], True
        try:
            st = os.stat(child, dir_fd=cfd, follow_symlinks=False)
        except OSError:
            continue
        seen[0] += 1
        if stat.S_ISREG(st.st_mode):
            seen[1] += st.st_size
        elif stat.S_ISDIR(st.st_mode) and depth < MAX_DELETE_DEPTH:
            try:
                sub = os.open(child, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=cfd)
            except OSError:
                partial = True
                continue
            try:
                partial = _tree_count_fd(sub, deadline, limit, depth + 1, seen)[2] or partial
            finally:
                os.close(sub)
            if partial and deadline is not None and (seen[0] >= limit
                                                     or time.monotonic() > deadline):
                return seen[0], seen[1], True
    return seen[0], seen[1], partial


FD_LIMIT_WANTED = 4096


def _fs_type(dev):
    """The Linux filesystem type ("proc", "ext4") of the device dev, from /proc/self/mountinfo;
    None on other systems or when it can't be told."""
    if not sys.platform.startswith("linux"):
        return None
    try:
        with open("/proc/self/mountinfo", encoding="utf-8", errors="replace") as f:
            return _mount_fs_type(f, dev)
    except OSError:
        return None


def _mount_fs_type(lines, dev):
    """The filesystem type of dev in mountinfo lines ("36 25 0:22 / /sys rw - sysfs sysfs rw")."""
    want = "%d:%d" % (os.major(dev), os.minor(dev))
    for line in lines:
        head, _, tail = line.partition(" - ")
        fields = head.split()
        if len(fields) > 2 and fields[2] == want and tail.split():
            return tail.split()[0]
    return None


def _system_file(real, st):
    """True for a file on a Linux pseudo filesystem (/proc, /sys), or any that reports size 0,
    whose size may be made up so it must be read to its end; refuses one whose reading would
    take data from the system."""
    fs = _fs_type(st.st_dev)
    if fs not in PSEUDO_FS:
        return st.st_size == 0  # may be one too, on a filesystem not listed (FUSE: lxcfs)
    if fs in UNREADABLE_FS or (fs == "proc" and os.path.basename(real) == "kmsg"):
        raise FilesError(400, "not_a_file", "Reading this system file would take its data "
                                            "away from the system, so SimpleAdmin doesn't.")
    return True


def _no_system_copy():
    return FilesError(400, "not_a_file", "System files (/proc, /sys) can't be copied. "
                                         "Download or open them instead.")


def _read_unsized(fd, cap):
    """Up to cap + 1 bytes of a system file, read to its end without waiting: one that would
    wait for data, or that can't be read, is refused."""
    os.set_blocking(fd, False)
    chunks, total = [], 0
    while total <= cap:
        try:
            chunk = os.read(fd, min(CHUNK, cap + 1 - total))
        except BlockingIOError:
            raise FilesError(400, "not_a_file", "This file only gives data as it happens, so "
                                                "it can't be opened here.") from None
        except PermissionError:
            raise _denied("read this file") from None
        except OSError:
            raise FilesError(400, "not_a_file", "This system file can't be read.") from None
        if not chunk:
            break
        chunks.append(chunk)
        total += len(chunk)
    return b"".join(chunks)


def _raise_fd_limit():
    """A deep copy holds two descriptors per level and runs beside other requests; macOS
    starts processes with a soft limit of 256. Raise it toward FD_LIMIT_WANTED (never above the
    hard limit). Where it can't be raised, Files still works, with less headroom."""
    try:
        import resource
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        want = FD_LIMIT_WANTED if hard == resource.RLIM_INFINITY else min(hard, FD_LIMIT_WANTED)
        if soft != resource.RLIM_INFINITY and soft < want:
            resource.setrlimit(resource.RLIMIT_NOFILE, (want, hard))
    except (ImportError, ValueError, OSError):
        pass


def _move_by_link(sfd, sname, dfd, name):
    """Moves a non-folder by a hard link (which fails if name exists, with no window for a
    race), then removing the old name. False where the disk can't make hard links."""
    try:
        os.link(sname, name, src_dir_fd=sfd, dst_dir_fd=dfd, follow_symlinks=False)
    except FileExistsError:
        raise _exists() from None
    except OSError as exc:
        if exc.errno in (errno.EXDEV, errno.EACCES):
            raise
        return False  # EPERM, ENOTSUP, EMLINK...: fall back to rename
    except NotImplementedError:
        return False
    try:
        os.unlink(sname, dir_fd=sfd)
    except BaseException:
        _unlink_quietly(name, dfd)  # the old name stays, so the new one must go
        raise
    return True


def _chmod_at(dfd, parts, mode):
    """Sets the mode of the folder dfd/parts..., opened step by step without following
    links."""
    fd = os.dup(dfd)
    try:
        for part in parts:
            nxt = os.open(part, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        os.fchmod(fd, mode)
    finally:
        os.close(fd)


def _remove_own(dfd, name, depth=0):
    """Removes a tree SimpleAdmin itself was building (a copy's temporary folder): folders are
    made writable first, so a copied read-only folder can't keep its files. Never follows a
    link. Quiet: it is cleanup after another error."""
    try:
        st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
        if not stat.S_ISDIR(st.st_mode):
            os.unlink(name, dir_fd=dfd)
            return
        cfd = os.open(name, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=dfd)
        try:
            os.fchmod(cfd, 0o700)
            if depth < 4 * MAX_DELETE_DEPTH:
                for child in os.listdir(cfd):
                    _remove_own(cfd, child, depth + 1)
        finally:
            os.close(cfd)
        os.rmdir(name, dir_fd=dfd)
    except OSError:
        pass


def _unlink_quietly(name, dfd=None):
    try:
        os.unlink(name, dir_fd=dfd)
    except OSError:
        pass
