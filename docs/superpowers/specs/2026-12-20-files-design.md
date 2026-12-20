# Files and editor (milestone 0.3, first half): short design

Written 2026-12-20 while the owner was away, on their instruction to carry on without questions.
The main spec (`2026-12-17-simpleadmin-design.md`) already decides the feature; this fills in what
it leaves to the builder. Every **(my call)** is unreviewed: check those first.

## From the spec (decided)

- Files: browse, upload (drag and drop, several files), download, new folder, rename, delete.
- Editor: open and save text files in the browser; UTF-8 up to 1 MB; line numbers; warns before
  saving over a file that changed on disk since it was opened (mtime + size).
- Every path is resolved (symlinks followed) and must stay inside `FILE_ROOT`. Downloads are sent
  as attachments. Names and contents are shown only as text. Uploads and downloads stream.
- Destructive actions (delete) need a confirmation step. `FEATURES["files"]` and
  `FEATURES["editor"]` switch them off. Runs as whoever started it; a refusal from the system is a
  clear message, never a silent failure.

## Non-goals (my call)

Moving between folders (rename stays in one folder), copy, zip/unzip, permissions/owner editing,
search across folders, previews of images or PDFs, hidden-file settings (dot files are listed),
binary editing. Windows: same API with the Windows server (contract tests skip for `ps`, like users).

## API (my call on shapes)

Paths are **relative to `FILE_ROOT`**, `/`-separated, `""` meaning the root. The server never
returns or accepts an absolute path, so the UI can't learn or aim outside the root.

| Method and path | Feature | Result |
| --- | --- | --- |
| `GET /api/files?path=` | files | `{path, entries:[{name, type: dir|file|link|other, size, mtime}]}`, folders first then by name |
| `GET /api/files/download?path=` | files | the file, streamed, `Content-Disposition: attachment` (RFC 6266 `filename*`), `application/octet-stream` |
| `POST /api/files/upload?path=<folder>&name=<name>[&overwrite=1]` | files | raw body streamed to a temp file in that folder, then renamed into place; `201`; `409 exists` without overwrite |
| `POST /api/files/mkdir {path, name}` | files | `201` |
| `POST /api/files/rename {path, name}` | files | renames the entry at `path` to `name` in the same folder; `409 exists` |
| `POST /api/files/delete {path}` | files | a file, a link (the link, never its target) or a folder with everything in it; never the root |
| `GET /api/files/text?path=` | editor | `{text, mtime_ns, size}`; `413 too_large` over 1 MB; `415 not_text` when not UTF-8 (or contains NUL) |
| `POST /api/files/text {path, text, expect:{mtime_ns,size}|null}` | editor | saves atomically, keeping the file's mode; `409 changed` when `expect` doesn't match what is on disk; `expect: null` creates a new file or overwrites knowingly |

Errors: `400 bad_name` (empty, `.`, `..`, contains `/` or NUL, over 255 bytes), `403 outside_root`,
`404 not_found`, `403 permission_denied` ("SimpleAdmin's account isn't allowed to … Start it as
administrator / with sudo, or pick another folder."), `409 exists`, `409 changed`, `507 no_space`.

## Confinement (the security core)

- The root is `realpath(FILE_ROOT)` at start-up.
- To list, read, download or write *through* a path: `realpath` of the target must be the root or
  inside it (`commonpath`), else `outside_root`. A symlink that leaves the root is listed (type
  `link`) but can't be opened.
- To act *on* an entry (rename, delete, upload/mkdir into a folder): its **parent** is resolved
  and checked, and the entry is handled with `lstat` / `os.rename` / `unlink` on that name,
  so deleting a link never touches its target, and a link can't redirect where a new file lands
  (temp files are opened with `O_CREAT|O_EXCL|O_NOFOLLOW`).
- Folder delete uses `shutil.rmtree` on the resolved inside path, which doesn't follow links.

## Streaming and limits (my call)

- Upload: `Content-Length` required (no chunked), read in 64 KiB chunks; the watchdog is re-armed
  per chunk with a 30 s **no-progress** deadline instead of the 15 s absolute JSON deadline; free
  space is checked first (`507 no_space`); the temp file is removed on any failure. No size cap
  beyond free space.
- Download: 64 KiB chunks with `Content-Length`; a folder can't be downloaded.
- Upload, download and editor reads count as activity (they are user actions).

## UI (my call)

- **Files** section: breadcrumb (root shown as "Home" or the root folder's name), a list with name,
  size and modified time (24-hour), folders first. Click a folder to open it; a file's row has
  **Download**, **Edit** (only for files up to 1 MB with the editor on), **Rename**, **Delete**.
  Toolbar: **Upload** (file picker, several files) and **New folder**; dropping files on the list
  uploads them. Uploads show per-file progress (XMLHttpRequest, for upload progress) and ask
  before replacing an existing file. The current folder lives in memory (no URL change).
- **Editor**: opens over the Files section: file name, a line-number gutter beside a plain
  `textarea`, **Save** (and Ctrl/Cmd+S), **Close** (asks when there are unsaved changes). A `409
  changed` offers **Overwrite**, **Reload** or **Cancel**. `415`/`413` say why it can't be edited
  and offer Download.
- Delete asks first and names what goes ("Delete the folder *logs* and everything in it?").
- Empty, loading, error and success states; every name with `textContent`.

## Approaches

- JSON + raw-body upload, relative paths (chosen): simple, streams, nothing absolute crosses the
  wire.
- multipart/form-data upload: the browser default, but `cgi` is gone in Python 3.13 and a
  hand-written multipart parser is more risk than a raw body.
- WebSocket upload: resumable, but far more code for a LAN tool.
