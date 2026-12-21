# Editor: syntax colours and line count

Date: 2026-12-21. Asked for by the owner on 2026-12-20 ("add color highlighting to supported files",
answered "Both" to icons in the list and colours in the editor; "add row count aswell").

## Intent

Make the editor easier to read for the config files and scripts an admin opens most, and say where
the cursor is. The list's coloured icons are done; this is the editor half.

## Goals

- Colours for comments, strings, numbers, keywords, constants (`true`, `null`), keys (JSON, YAML,
  TOML, INI), variables (`$x` in shell and PowerShell), tags and attributes (HTML/XML), headings
  and code (Markdown).
- Languages, by file extension and, for files without one, by a `#!` first line: Python, JavaScript
  and TypeScript, JSON, shell (sh, bash, zsh, fish), PowerShell, YAML, TOML, INI and `.conf`/`.cfg`/
  `.env`, Markdown, HTML and XML, CSS, SQL. Anything else stays plain.
- A status line under the text: `Line 12 of 340, column 4` (24 h clock rule not involved).
- Dark and light colours, each readable on the editor's background (contrast at least 4.5:1).

## Non-goals

- No parser, no folding, no autocomplete, no error marks. A colouring that is occasionally wrong
  in an unusual construct is fine; one that hides or shifts text is not.
- No third-party highlighter (no dependency rule; a library would also be far bigger than needed).

## Anti-goals

- The text must stay exactly what the textarea holds: the colouring is a layer *under* a
  transparent-text textarea, built with `textContent` only (no `innerHTML`, untrusted file data).
- Typing must not lag: colouring is redone at most once per frame, and is off (with a note) for
  files over 200 KB.

## Approaches

1. **Coloured layer under a textarea (chosen, my call).** A `<pre>` behind the textarea with the
   same font, padding, tab size and no wrapping; the textarea's text is transparent with a visible
   caret; scrolling is mirrored. Keeps every native editing behaviour (undo, IME, mobile keyboards,
   selection) and the existing tests.
2. `contenteditable` with spans: full control, but undo, IME and paste become our problem, and
   untrusted text in an editable DOM is a larger risk.
3. A library (CodeMirror, Prism): ruled out by the no-dependency rule and size.

## Design

- `src/ui/js/highlight.js`: `languageFor(name, firstLine)` → a language id or `null`;
  `tokens(text, lang)` → `[[kind|null, text], …]` whose texts join back to exactly `text`.
  Each language is an ordered list of sticky regular expressions tried at the current position;
  no match takes one character as plain. Kinds: `comment`, `string`, `number`, `keyword`,
  `literal`, `key`, `variable`, `tag`, `attr`, `heading`, `code`.
- `editor.js`: frame = gutter + a stack (the `<pre>` layer and the textarea). `paint()` rebuilds
  the layer's spans in a `requestAnimationFrame` after input; the layer's scroll follows the
  textarea's. Over 200 KB (or no language) the layer is not built and the text is shown in the
  normal colour; over 200 KB the note says "Colours are off for files over 200 KB".
- Status: `Line L of N, column C` from `selectionStart` (columns count UTF-16 code units, 1-based),
  updated on input, click, keyup and `selectionchange`; `aria-live` off (it changes on every key).
- CSS tokens `--sa-hl-*` for dark and light, contrast checked against the modal background.

## Left to the builder

The exact regular expressions per language, and the colour values within the contrast rule.
