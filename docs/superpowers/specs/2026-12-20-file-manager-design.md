# Files as a file manager: new file, a context menu, copy, cut, paste, move, properties

Requested 2026-12-20: "add the ability to create new files. then change the hamburger menu to the
right of files and folders, change it to a rightclick menu and add common file browser features
like, open, edit, delete, rename, properties, move to, copy, cut etc".

## Goals

- **New file**: an empty file in the current folder, opened in the editor straight away.
- **A context menu instead of the ☰ button** on every row: right-click with a mouse, press and
  hold on a touch screen, Shift+F10 or the Menu key from the keyboard. Right-click on the empty
  part of the list opens the folder's own menu.
- **Common actions**: Open, Edit, Download, Cut, Copy, Paste, Rename, Move to…, Copy to…,
  Delete, Properties; plus New file, New folder, Paste, Upload and Refresh on the folder menu.
- Keyboard shortcuts on a focused row: Enter opens, F2 renames, Delete deletes (with the usual
  confirmation), Ctrl/Cmd+C, Ctrl/Cmd+X, Ctrl/Cmd+V.

## Non-goals (this round)

- Selecting several items at once (every action works on one item). (my call: multi-select is a
  separate feature with its own UI; one item covers the request.)
- Moving between disks: refused with a clear message (copy, then delete the original).
  (my call: a silent copy-and-delete fallback makes a "move" non-atomic and slow.)
- Downloading a folder (would need zip). Changing permissions or owner from Properties.
- Windows: the Windows server gets the same routes later (the contract tests skip `ps`, as for the
  rest of Files).

## Approaches considered

1. **Server-side copy and move with new endpoints** (chosen). Every source and destination folder
   goes through the same checked descriptors as today; nothing leaves the server.
2. Copy in the browser (download, then upload). Simple server, but slow, doubles the traffic,
   can't copy folders, and loses permissions. Rejected.
3. Move as "rename with a path". Would widen `rename`'s meaning; a separate `move` keeps rename's
   contract unchanged. Rejected.

## API (new routes, documented in docs/api.md)

- `POST /api/files/new` `{path, name}`: creates an empty file (`O_CREAT | O_EXCL | O_NOFOLLOW`,
  mode 0666 minus the umask). `409 exists` if anything has that name.
- `POST /api/files/move` `{from, to, name?}`: moves the entry `from` into folder `to`, under
  `name` (default: its own name). Never replaces: `409 exists`. A folder can't go into itself or
  anything inside it (`400 into_itself`). Different disks: `400 other_disk`. Moving into the
  folder it is already in under the same name does nothing.
- `POST /api/files/copy` `{from, to, name?}`: copies a file or a whole folder. Never replaces
  (`409 exists`). The copy is built under a temporary `.sa-<hex>.tmp` name in the destination
  and renamed into place at the end, so a failed or refused copy leaves nothing behind. Links
  inside are copied as links (never followed); devices and FIFOs are skipped. Permission bits are
  kept without setuid, setgid or sticky. Refused up front: more than 64 levels (`400 too_deep`),
  not enough free space (`507 no_space`), a folder into itself (`400 into_itself`). Each file
  copied counts as activity for the idle timeout.
- `GET /api/files/info?path=`: `{name, path, type, size, mtime, ctime, mode ("rwxr-xr-x"),
  mode_octal ("0755"), owner, group, link_inside (the target relative to the root, or null),
  items}` where for a folder `size` and `items` are counted (stopping at 100 000 entries or 3 s,
  then `partial: true`). A link that points outside the root never reveals its target. (my call:
  owner/group by name when known, else the number.)

## UI

- Header: **New file**, **New folder**, **Upload**; a **Paste** button appears beside them when
  something has been cut or copied ("Paste notes.txt"), with an × to clear it.
- Rows: the ☰ button is gone. A short muted hint under the list: "Right-click, or press and hold,
  for more." The row's main button still opens a folder or edits a text file on click.
- The menu (Låda Glass `.lg-menu`, `LadaGlass.contextMenu`), items by type:
  - file: Open, Edit (text ≤ 1 MB, editor on), Download, ─, Cut, Copy, ─, Rename, Move to…,
    Copy to…, ─, Properties, ─, Delete (danger)
  - folder: Open, ─, Cut, Copy, Paste into (when something is held), ─, Rename, Move to…,
    Copy to…, ─, Properties, ─, Delete
  - link outside: Rename, Properties, Delete
  - empty area: New file, New folder, Upload, Paste (when held), Refresh
  - "Open" on a file edits it if it can, otherwise downloads it.
- Cut marks the row dimmed until it is pasted or cleared; a paste of a cut item moves it and
  clears the clipboard; a copied item stays held for more pastes. (my call: the clipboard lives in
  memory for this page only.)
- A paste where the name is taken asks: **Keep both** (the next free "name copy", "name copy 2",
  before the extension) or **Cancel**. Paste of a cut item into its own folder does nothing.
  (my call: no Replace on paste; Replace would need a merge rule for folders.)
- Move to… / Copy to…: a dialog with a small folder browser (breadcrumbs, folders only, Up),
  "Move here" / "Copy here".
- Properties: a dialog listing the info fields above in a two-column list; 24-hour times.
- Press and hold: 550 ms on a touch pointer opens the menu at the finger (Android fires
  `contextmenu` itself; iOS doesn't, so the page sends one); the click that follows is swallowed,
  and the row has `-webkit-touch-callout: none`.

## Security

All new writes go through `_parent_fd`/`_folder_fd` descriptors checked inside the root, for both
ends. Copying never follows a link (a link inside a copied folder is recreated with the same
target text, and stays a "link outside" if it pointed outside). The "into itself" check compares
the destination descriptor's real path with the source folder's. Everything new is behind
`FEATURES["files"]`; the Origin/header checks apply to the new POSTs.

## Left to the builder

Exact copy wording, icons in the menu, the hint's placement.
