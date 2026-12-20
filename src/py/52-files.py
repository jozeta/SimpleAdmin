# Files section: everything the file browser and the editor do, confined to FILE_ROOT.
# Paths cross the network relative to the root ("" is the root, "/"-separated); an absolute path
# is never accepted or returned. Through-paths (list, read, download, write into) are resolved
# with symlinks followed and must stay inside the root; an entry acted on itself (rename, delete,
# a new name) has only its parent resolved, so a link is handled as a link, never its target.
import os
import secrets
import shutil
import stat
import urllib.parse

MAX_NAME_BYTES = 255
MAX_TEXT_BYTES = 1024 * 1024  # the editor's limit
CHUNK = 64 * 1024
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


class FilesError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code


def _not_found():
    return FilesError(404, "not_found", "There is no such file or folder.")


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
        fallback, urllib.parse.quote(name, safe=""))


class FileArea:
    def __init__(self, root):
        self.root = os.path.realpath(os.fspath(root))

    # ---- resolving

    def _within(self, real):
        return real == self.root or real.startswith(self.root.rstrip(os.sep) + os.sep)

    def inside(self, rel):
        """The real path of rel with every link followed; FilesError unless it is inside."""
        real = os.path.realpath(os.path.join(self.root, *_parts(rel)))
        if not self._within(real):
            raise FilesError(403, "outside_root", "That is outside the folder SimpleAdmin may "
                                                  "use (FILE_ROOT).")
        return real

    def entry(self, rel):
        """(real parent folder, name) for acting on the entry itself, not where it points."""
        parts = _parts(rel)
        if not parts:
            raise FilesError(400, "bad_path", "That can't be done to the top folder.")
        name = check_name(parts[-1])
        return self.inside("/".join(parts[:-1])), name

    def rel(self, real):
        return "" if real == self.root else os.path.relpath(real, self.root).replace(os.sep, "/")

    # ---- reading

    def _kind(self, full, st):
        if stat.S_ISLNK(st.st_mode):
            real = os.path.realpath(full)
            if not self._within(real):
                return "link", st
            try:
                st = os.stat(real)
            except OSError:
                return "link", st
        if stat.S_ISDIR(st.st_mode):
            return "dir", st
        if stat.S_ISREG(st.st_mode):
            return "file", st
        return "other", st

    def listing(self, rel):
        folder = self.inside(rel)
        try:
            names = os.listdir(folder)
        except FileNotFoundError:
            raise _not_found() from None
        except NotADirectoryError:
            raise FilesError(400, "not_a_folder", "That is a file, not a folder.") from None
        except PermissionError:
            raise _denied("open this folder") from None
        entries = []
        for name in names:
            full = os.path.join(folder, name)
            try:
                kind, st = self._kind(full, os.lstat(full))
            except OSError:
                continue  # gone since listdir
            entries.append({"name": name, "type": kind,
                            "size": st.st_size if kind == "file" else 0,
                            "mtime": st.st_mtime})
        entries.sort(key=lambda e: (e["type"] != "dir", e["name"].lower(), e["name"]))
        return {"path": self.rel(folder), "entries": entries}

    def open_download(self, rel):
        """(binary file object, size, name) of a regular file inside the root."""
        real = self.inside(rel)
        try:
            fd = os.open(real, os.O_RDONLY | os.O_NONBLOCK)
        except FileNotFoundError:
            raise _not_found() from None
        except PermissionError:
            raise _denied("read this file") from None
        except IsADirectoryError:
            raise FilesError(400, "not_a_file", "A folder can't be downloaded.") from None
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            os.close(fd)
            raise FilesError(400, "not_a_file", "Only files can be downloaded.")
        parts = _parts(rel)
        return os.fdopen(fd, "rb"), st.st_size, parts[-1] if parts else os.path.basename(real)

    # ---- changing

    def _folder(self, rel):
        folder = self.inside(rel)
        if not os.path.isdir(folder):
            raise _not_found() if not os.path.lexists(folder) else \
                FilesError(400, "not_a_folder", "That is a file, not a folder.")
        return folder

    def mkdir(self, rel, name):
        folder = self._folder(rel)
        try:
            os.mkdir(os.path.join(folder, check_name(name)))
        except FileExistsError:
            raise FilesError(409, "exists", "Something with that name is already there.") \
                from None
        except PermissionError:
            raise _denied("create a folder here") from None

    def rename(self, rel, new_name):
        folder, name = self.entry(rel)
        check_name(new_name)
        old = os.path.join(folder, name)
        new = os.path.join(folder, new_name)
        if not os.path.lexists(old):
            raise _not_found()
        if new_name != name and os.path.lexists(new):
            raise FilesError(409, "exists", "Something with that name is already there.")
        try:
            os.rename(old, new)
        except PermissionError:
            raise _denied("rename this") from None

    def delete(self, rel):
        folder, name = self.entry(rel)
        full = os.path.join(folder, name)
        try:
            st = os.lstat(full)
        except FileNotFoundError:
            raise _not_found() from None
        try:
            if stat.S_ISDIR(st.st_mode):
                shutil.rmtree(full)  # removes links inside, never follows them
            else:
                os.unlink(full)      # a link goes, its target stays
        except PermissionError:
            raise _denied("delete this") from None

    def _temp_beside(self, folder):
        """(fd, path) of a new private temp file in folder, never through a link."""
        for _ in range(16):
            path = os.path.join(folder, ".sa-%s.tmp" % secrets.token_hex(8))
            try:
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW, 0o666)
                return fd, path
            except FileExistsError:
                continue
            except PermissionError:
                raise _denied("write in this folder") from None
        raise FilesError(500, "internal", "Couldn't create a temporary file.")

    def _place(self, tmp, target, overwrite):
        """Moves the finished temp file into place: replacing only when asked (a link at target
        is replaced as a link, its target untouched)."""
        if overwrite:
            os.replace(tmp, target)
            return
        try:
            os.link(tmp, target)  # fails if target exists, with no window for a race
        except FileExistsError:
            raise FilesError(409, "exists", "A file with that name is already there.") from None
        except OSError:
            if os.path.lexists(target):
                raise FilesError(409, "exists", "A file with that name is already there.") \
                    from None
            os.replace(tmp, target)
            return
        os.unlink(tmp)

    def upload(self, rel, name, length, read, overwrite):
        """Streams length bytes from read(n) into rel/name. read returns b"" when the sender
        stops; a short body is refused and leaves nothing behind."""
        folder = self._folder(rel)
        target = os.path.join(folder, check_name(name))
        try:
            st = os.lstat(target)
        except FileNotFoundError:
            st = None
        if st is not None:
            if stat.S_ISDIR(st.st_mode):
                raise FilesError(409, "is_folder", "A folder with that name is already there.")
            if not overwrite:
                raise FilesError(409, "exists", "A file with that name is already there.")
        if shutil.disk_usage(folder).free < length:
            raise FilesError(507, "no_space", "There isn't enough free space for this file.")
        fd, tmp = self._temp_beside(folder)
        try:
            with os.fdopen(fd, "wb") as f:
                left = length
                while left > 0:
                    chunk = read(min(left, CHUNK))
                    if not chunk:
                        raise FilesError(400, "cut_short", "The upload was cut short.")
                    f.write(chunk)
                    left -= len(chunk)
                f.flush()
                os.fsync(f.fileno())
            if st is not None and stat.S_ISREG(st.st_mode):
                os.chmod(tmp, stat.S_IMODE(st.st_mode))
            self._place(tmp, target, overwrite)
        except BaseException:
            _unlink_quietly(tmp)
            raise

    # ---- text (the editor)

    def read_text(self, rel):
        real = self.inside(rel)
        try:
            fd = os.open(real, os.O_RDONLY | os.O_NONBLOCK)
        except FileNotFoundError:
            raise _not_found() from None
        except PermissionError:
            raise _denied("read this file") from None
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            os.close(fd)
            raise FilesError(400, "not_a_file", "Only files can be opened.")
        with os.fdopen(fd, "rb") as f:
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
        return {"text": text, "mtime_ns": st.st_mtime_ns, "size": st.st_size}

    def write_text(self, rel, text, expect):
        """Saves text at rel. expect {mtime_ns, size} must match the file on disk (else 409
        changed); None saves anyway (a new file, or "Overwrite"). Keeps the file's mode."""
        if not isinstance(text, str):
            raise FilesError(400, "bad_request", "Send the text as a string.")
        data = text.encode("utf-8", "surrogatepass")
        if len(data) > MAX_TEXT_BYTES:
            raise FilesError(413, "too_large", "Files over 1 MB can't be saved here.")
        folder, name = self.entry(rel)
        target = os.path.join(folder, name)
        if os.path.islink(target):
            target = self.inside(rel)  # an inside link: write its target, keep the link
            folder = os.path.dirname(target)
        try:
            st = os.stat(target)
        except FileNotFoundError:
            st = None
        if st is not None and not stat.S_ISREG(st.st_mode):
            raise FilesError(400, "not_a_file", "Only files can be saved.")
        if expect is not None:
            if not isinstance(expect, dict) or st is None or \
                    expect.get("mtime_ns") != st.st_mtime_ns or expect.get("size") != st.st_size:
                raise FilesError(409, "changed", "The file changed on disk since it was opened.")
        fd, tmp = self._temp_beside(folder)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            if st is not None:
                os.chmod(tmp, stat.S_IMODE(st.st_mode))
            os.replace(tmp, target)
        except BaseException:
            _unlink_quietly(tmp)
            raise
        after = os.stat(target)
        return {"mtime_ns": after.st_mtime_ns, "size": after.st_size}


def _unlink_quietly(path):
    try:
        os.unlink(path)
    except OSError:
        pass
