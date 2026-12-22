// Lint for the web app in src/ui only (vendor/ and dist/ are not ours to lint).
import nounsanitized from "eslint-plugin-no-unsanitized";

export default [
  {
    files: ["src/ui/**/*.js"],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: "module",
      globals: {
        window: "readonly", document: "readonly", fetch: "readonly", WebSocket: "readonly",
        URLSearchParams: "readonly", XMLHttpRequest: "readonly", TextEncoder: "readonly", localStorage: "readonly", MouseEvent: "readonly", Element: "readonly",
        location: "readonly", console: "readonly", setTimeout: "readonly", clearTimeout: "readonly",
        setInterval: "readonly", clearInterval: "readonly", requestAnimationFrame: "readonly",
        cancelAnimationFrame: "readonly", matchMedia: "readonly", performance: "readonly",
        Intl: "readonly", LadaGlass: "readonly", HTMLElement: "readonly", Event: "readonly", crypto: "readonly", sessionStorage: "readonly", history: "readonly", CSS: "readonly",
        getComputedStyle: "readonly",
        navigator: "readonly",
        ResizeObserver: "readonly", URL: "readonly", Blob: "readonly", AbortController: "readonly", Uint8Array: "readonly",
      },
    },
    plugins: { "no-unsanitized": nounsanitized },
    rules: {
      "no-unsanitized/method": "error",
      "no-unsanitized/property": "error",
      "no-eval": "error",
      "no-implied-eval": "error",
      "no-new-func": "error",
      "no-undef": "error",
      "no-unused-vars": "error",
    },
  },
];
