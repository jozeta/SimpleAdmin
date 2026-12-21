// Syntax colours for the editor (docs/superpowers/specs/2026-12-21-editor-colours-design.md).
//   languageFor(name, firstLine) -> a language id, or null for plain text
//   tokens(text, lang) -> [[kind | null, text], ...] whose texts join back to exactly `text`
// Each language is a set of modes, each an ordered list of sticky rules tried where the scan
// stands; a rule may enter (push) or leave (pop) a mode, as a double-quoted shell string does
// so that its $variables get their own colour. Where no rule matches, a word (checked against
// the language's keywords and constants) or one character is taken as it is. Never a parser:
// an odd construct may be coloured wrongly, but the text itself is always returned unchanged.

const END = "(?![\\s\\S])";  // the end of the whole text (with the m flag, $ is a line's end)
const re = (source, flags = "") => new RegExp(source, `y${flags}`);
const words = (list) => new Set(list.split(" "));

const NUMBER = { re: re("(?:0[xX][\\da-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|\\d[\\d_]*(?:\\.\\d[\\d_]*)?(?:[eE][+-]?\\d+)?)\\b"), kind: "number" };
const DQ = { re: re('"(?:[^"\\\\\\n]|\\\\.)*"?'), kind: "string" };
const SQ = { re: re("'(?:[^'\\\\\\n]|\\\\.)*'?"), kind: "string" };
const HASH_COMMENT = { re: re("#.*"), kind: "comment" };
const C_COMMENTS = [
  { re: re("//.*"), kind: "comment" },
  { re: re(`/\\*[\\s\\S]*?(?:\\*/|${END})`), kind: "comment" },
];
// No lookbehind anywhere (Safari before 16.4 can't compile it and would fail to load the app):
// a rule's `prev` must match the character before (or it is the text's start), and its `bol`
// must match what stands before it on its line (never more than 64 characters: a longer
// prefix is not indentation).
const INDENT = /^[ \t]*$/;
// A # that starts a comment in a shell or YAML: at a line's start or after a space.
const SPACED_HASH_COMMENT = { re: re("#.*"), prev: /[\s;|&(]/, kind: "comment" };
const SHELL_VAR = { re: re("\\$(?:\\{[^}\\n]*\\}?|[A-Za-z_]\\w*|[0-9@#?$!*-])"), kind: "variable" };
const PS_VAR = { re: re("\\$(?:\\{[^}\\n]*\\}?|[A-Za-z_][\\w:]*|[?$^_])"), kind: "variable" };

const LANGS = {
  python: {
    keywords: words("and as assert async await break class continue def del elif else except finally for from global if import in is lambda match case nonlocal not or pass raise return try while with yield"),
    literals: words("True False None self cls"),
    main: [
      HASH_COMMENT,
      { re: re(`[rRbBuUfF]{0,2}(?:"""[\\s\\S]*?(?:"""|${END})|'''[\\s\\S]*?(?:'''|${END}))`), kind: "string" },
      { re: re("[rRbBuUfF]{1,2}(?=['\"])") , kind: "string" },
      DQ, SQ,
      { re: re("@[\\w.]+"), kind: "attr" },
      NUMBER,
    ],
  },
  js: {
    keywords: words("async await break case catch class const continue debugger default delete do else export extends finally for from function if import in instanceof let new of return static super switch this throw try typeof var void while with yield interface type enum implements private protected public readonly declare namespace abstract as satisfies keyof"),
    literals: words("true false null undefined NaN Infinity"),
    main: [
      ...C_COMMENTS,
      { re: re("`(?:[^`\\\\]|\\\\[\\s\\S])*`?"), kind: "string" },
      DQ, SQ,
      NUMBER,
    ],
  },
  json: {
    literals: words("true false null"),
    main: [
      ...C_COMMENTS,  // JSON with comments (tsconfig, VS Code settings)
      { re: re('"(?:[^"\\\\\\n]|\\\\.)*"(?=\\s*:)'), kind: "key" },
      DQ,
      { re: re("-?\\d+(?:\\.\\d+)?(?:[eE][+-]?\\d+)?"), kind: "number" },
    ],
  },
  shell: {
    keywords: words("if then else elif fi for while until do done case esac in function select return exit export local readonly declare unset source alias break continue time"),
    literals: words("true false"),
    main: [
      SPACED_HASH_COMMENT,
      { re: re("'[^']*'?"), kind: "string" },
      { re: re('"'), kind: "string", push: "dq" },
      SHELL_VAR,
      NUMBER,
    ],
    dq: [
      { re: re("\\\\[\\s\\S]"), kind: "string" },
      SHELL_VAR,
      { re: re('"'), kind: "string", pop: true },
      { re: re('[^"\\\\$]+|\\$'), kind: "string" },
    ],
  },
  powershell: {
    fold: true,
    keywords: words("begin break catch class continue data do dynamicparam else elseif end enum exit filter finally for foreach function if in param process return switch throw trap try until using while -eq -ne -gt -ge -lt -le -like -notlike -match -notmatch -contains -notcontains -in -notin -and -or -not -xor -is -isnot -as -replace -split -join"),
    literals: words("$true $false $null"),
    main: [
      { re: re(`<#[\\s\\S]*?(?:#>|${END})`), kind: "comment" },
      HASH_COMMENT,
      { re: re("\\$(?:true|false|null)\\b", "i"), kind: "literal" },
      { re: re("'(?:[^']|'')*'?"), kind: "string" },
      { re: re('"'), kind: "string", push: "dq" },
      PS_VAR,
      { re: re("-[A-Za-z]+\\b"), kind: "word" },
      { re: re("[A-Za-z]+-[A-Za-z]\\w*"), kind: "attr" },
      NUMBER,
    ],
    dq: [
      { re: re("`[\\s\\S]|\"\""), kind: "string" },
      PS_VAR,
      { re: re('"'), kind: "string", pop: true },
      { re: re('[^"`$]+|\\$'), kind: "string" },
    ],
  },
  yaml: {
    literals: words("true false yes no on off null True False Yes No On Off Null TRUE FALSE NULL"),
    main: [
      SPACED_HASH_COMMENT,
      { re: re("[^\\s:#'\"\\-][^:\\n#]*?(?=[ \\t]*:(?:[ \\t]|$))", "m"), bol: /^[ \t]*(?:-[ \t]+)?$/, kind: "key" },
      { re: re("^(?:---|\\.\\.\\.)(?=\\s|$)", "m"), kind: "keyword" },
      DQ,
      { re: re("'(?:[^'\\n]|'')*'?"), kind: "string" },
      { re: re("[&*][\\w-]+"), kind: "variable" },
      { re: re("~"), kind: "literal" },
      NUMBER,
    ],
  },
  toml: {
    literals: words("true false inf nan"),
    main: [
      HASH_COMMENT,
      { re: re("^[ \\t]*\\[\\[?[^\\]\\n]*\\]?\\]?", "m"), kind: "tag" },
      { re: re("[\\w.\"'-]+(?=[ \\t]*=)"), bol: INDENT, kind: "key" },
      { re: re(`"""[\\s\\S]*?(?:"""|${END})|'''[\\s\\S]*?(?:'''|${END})`), kind: "string" },
      DQ,
      { re: re("'[^'\\n]*'?"), kind: "string" },
      NUMBER,
    ],
  },
  ini: {
    literals: words("true false yes no on off"),
    main: [
      { re: re("[;#].*"), bol: INDENT, kind: "comment" },
      { re: re("\\[[^\\]\\n]*\\]?"), bol: INDENT, kind: "tag" },
      { re: re("[^\\s=:;#\\[][^=:\\n]*?(?=[ \\t]*[=:])"), bol: /^[ \t]*(?:export[ \t]+)?$/, kind: "key" },
      DQ, SQ,
      { re: re("\\$\\{[^}\\n]*\\}?|%\\([^)\\n]*\\)s?"), kind: "variable" },
      NUMBER,
    ],
  },
  markdown: {
    main: [
      { re: re(`^(\`\`\`|~~~)[^\\n]*(?:\\n[\\s\\S]*?(?:^\\1[^\\n]*|${END})|${END})`, "m"), kind: "code" },
      { re: re("^#{1,6}(?:[ \\t].*)?$", "m"), kind: "heading" },
      { re: re("^>.*", "m"), kind: "comment" },
      { re: re("`[^`\\n]+`"), kind: "code" },
      { re: re("\\[[^\\]\\n]*\\]\\([^)\\n]*\\)"), kind: "attr" },
      { re: re("(\\*\\*|__)(?=\\S)[^\\n]{0,200}?\\S\\1"), kind: "keyword" },
      { re: re("^[ \\t]*(?:[-*+]|\\d+[.)])(?=[ \\t])", "m"), kind: "number" },
    ],
  },
  markup: {
    main: [
      { re: re(`<!--[\\s\\S]*?(?:-->|${END})`), kind: "comment" },
      { re: re(`<!\\[CDATA\\[[\\s\\S]*?(?:\\]\\]>|${END})`), kind: "string" },
      { re: re("<[?!][^>]*>?"), kind: "keyword" },
      { re: re("</?[A-Za-z][\\w:.-]*"), kind: "tag", push: "tag" },
      { re: re("&#?\\w+;"), kind: "literal" },
    ],
    tag: [
      { re: re("/?>"), kind: "tag", pop: true },
      { re: re("[^\\s=/>\"']+"), kind: "attr" },
      { re: re('"[^"]*"?'), kind: "string" },
      { re: re("'[^']*'?"), kind: "string" },
    ],
  },
  css: {
    keywords: words("!important"),
    main: [
      { re: re(`/\\*[\\s\\S]*?(?:\\*/|${END})`), kind: "comment" },
      DQ, SQ,
      { re: re("@[\\w-]+"), kind: "keyword" },
      { re: re("!important\\b", "i"), kind: "keyword" },
      { re: re("--?[A-Za-z_][\\w-]*(?=\\s*:(?!:))"), kind: "key" },
      { re: re("[A-Za-z-]+(?=\\s*:[^{};\\n]{0,200}[;}])"), prev: /[{;\s]/, kind: "key" },
      { re: re("#[\\da-fA-F]{3,8}\\b"), kind: "number" },
      { re: re("-?(?:\\d+\\.?\\d*|\\.\\d+)(?:%|[A-Za-z]+)?"), kind: "number" },
      { re: re("[.#][A-Za-z_-][\\w-]*"), kind: "tag" },
    ],
  },
  sql: {
    fold: true,
    keywords: words("select from where and or not insert into values update set delete create alter drop table view index join inner left right outer full cross on as group by order having limit offset union all distinct case when then else end begin commit rollback transaction primary key foreign references default unique check constraint if exists in is like between asc desc with returning grant revoke database schema trigger procedure function return returns declare"),
    literals: words("null true false"),
    main: [
      { re: re("--.*"), kind: "comment" },
      { re: re(`/\\*[\\s\\S]*?(?:\\*/|${END})`), kind: "comment" },
      { re: re("'(?:[^']|'')*'?"), kind: "string" },
      { re: re('"(?:[^"]|"")*"?'), kind: "key" },
      { re: re("`[^`]*`?"), kind: "key" },
      NUMBER,
    ],
  },
};

const WORD = re("[A-Za-z_\\u00C0-\\uFFFF][\\w\\u00C0-\\uFFFF]*");
const PS_WORD = re("-?[A-Za-z_][\\w]*");

const EXTENSIONS = {
  python: "py pyw pyi",
  js: "js mjs cjs jsx ts tsx mts cts",
  json: "json jsonc json5 webmanifest",
  shell: "sh bash zsh ksh fish command",
  powershell: "ps1 psm1 psd1",
  yaml: "yaml yml",
  toml: "toml",
  ini: "ini conf cfg env properties desktop service timer socket mount network",
  markdown: "md markdown",
  markup: "html htm xhtml xml svg plist xsd xsl",
  css: "css scss",
  sql: "sql",
};
const BY_EXT = new Map(Object.entries(EXTENSIONS).flatMap(([lang, exts]) => exts.split(" ").map((ext) => [ext, lang])));
// Dot files and names with no extension that are known kinds.
const BY_NAME = new Map(Object.entries({
  shell: ".bashrc .bash_profile .bash_logout .profile .zshrc .zprofile .zshenv .kshrc",
  ini: ".env .gitconfig .editorconfig .npmrc .curlrc .wgetrc",
  yaml: ".gitlab-ci.yml .clang-format",
}).flatMap(([lang, names]) => names.split(" ").map((n) => [n, lang])));
const SHEBANG = /^#!\S*(?:\s+-\S+)*\s*(?:\S*\/)?(?:env\s+(?:-\S+\s+)*)?(python|node|deno|bun|bash|sh|zsh|ksh|dash|fish|pwsh|powershell)[\d.]*\b/;
const SHEBANG_LANG = { python: "python", node: "js", deno: "js", bun: "js", pwsh: "powershell", powershell: "powershell" };

export function languageFor(name, firstLine = "") {
  const lower = String(name).toLowerCase();
  if (BY_NAME.has(lower)) return BY_NAME.get(lower);
  if (lower.startsWith(".env.")) return "ini";
  const dot = lower.lastIndexOf(".");
  if (dot > 0 && BY_EXT.has(lower.slice(dot + 1))) return BY_EXT.get(lower.slice(dot + 1));
  const bang = SHEBANG.exec(firstLine || "");
  if (bang) return SHEBANG_LANG[bang[1]] || "shell";
  return null;
}

export function tokens(text, lang) {
  const spec = LANGS[lang];
  if (!spec || !text) return text ? [[null, text]] : [];
  const out = [];
  let pos = 0;
  let lineStart = 0;  // where the line being scanned starts, kept as the scan moves on
  const add = (kind, piece) => {
    const nl = piece.lastIndexOf("\n");
    if (nl !== -1) lineStart = pos + nl + 1;
    const last = out[out.length - 1];
    if (last && last[0] === kind) last[1] += piece;
    else out.push([kind, piece]);
  };
  const word = spec.fold ? PS_WORD : WORD;
  const stack = ["main"];
  while (pos < text.length) {
    const mode = stack[stack.length - 1];
    let done = false;
    for (const rule of spec[mode]) {
      if (rule.prev && pos > 0 && !rule.prev.test(text[pos - 1])) continue;
      if (rule.bol && (pos - lineStart > 64 || !rule.bol.test(text.slice(lineStart, pos)))) continue;
      rule.re.lastIndex = pos;
      const m = rule.re.exec(text);
      if (!m || !m[0]) continue;
      add(rule.kind === "word" ? classify(spec, m[0]) : rule.kind, m[0]);
      pos += m[0].length;
      if (rule.push) stack.push(rule.push);
      else if (rule.pop && stack.length > 1) stack.pop();
      done = true;
      break;
    }
    if (done) continue;
    if (mode === "main") {
      word.lastIndex = pos;
      const m = word.exec(text);
      if (m && m[0]) {
        add(classify(spec, m[0]), m[0]);
        pos += m[0].length;
        continue;
      }
    }
    add(null, text[pos]);
    pos += 1;
  }
  return out;
}

function classify(spec, w) {
  const key = spec.fold ? w.toLowerCase() : w;
  if (spec.keywords && spec.keywords.has(key)) return "keyword";
  if (spec.literals && spec.literals.has(key)) return "literal";
  return null;
}
