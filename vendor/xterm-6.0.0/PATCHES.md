# xterm.js 6.0.0 and @xterm/addon-fit 0.11.0, as vendored

From npm: `@xterm/xterm@6.0.0` (`lib/xterm.mjs` → `xterm.js`, `css/xterm.css`, `LICENSE`) and
`@xterm/addon-fit@0.11.0` (`lib/addon-fit.mjs` → `addon-fit.js`). Both MIT. Source-map comments
removed (the maps aren't vendored).

## Patch: no inline styles (SimpleAdmin's CSP is `style-src 'self'`)

xterm adds three `<style>` elements and writes one `style` attribute, both blocked by the CSP.
The vendored `xterm.js` replaces them, each an exact one-time substitution:

1. A helper `__saStyle(document)` at the top of the file returns an object with a `textContent`
   setter and `remove()`, backed by a constructed `CSSStyleSheet` in `document.adoptedStyleSheets`.
2. `this._styleElement` (scroll bar colours), `this._dimensionsStyleElement` and
   `this._themeStyleElement` (DOM renderer) are created with `__saStyle(...)` instead of
   `createElement("style")` + `appendChild`.
3. `_addStyle(t,e)` (true-colour cells in the DOM renderer) appends to `t.style.cssText` instead of
   `setAttribute("style", ...)`.

`tests/py/test_build.py` checks that no `createElement("style")` or `setAttribute("style"` is left.
To update xterm: unpack the new packages, redo the substitutions, and run the UI tests (the
terminal tests fail on any CSP violation).
