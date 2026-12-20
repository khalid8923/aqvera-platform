// AQVERA IDE — Language definitions and syntax highlighting.
// Regex-based tokenizer for the supported languages. No external editor dependency.

import type { LanguageId, LanguageMeta } from "./types";

const KEYWORDS: Record<LanguageId, string[]> = {
  python: [
    "and", "as", "assert", "async", "await", "break", "class", "continue", "def", "del",
    "elif", "else", "except", "False", "finally", "for", "from", "global", "if", "import",
    "in", "is", "lambda", "None", "nonlocal", "not", "or", "pass", "raise", "return",
    "True", "try", "while", "with", "yield", "async", "await",
  ],
  javascript: [
    "break", "case", "catch", "class", "const", "continue", "debugger", "default", "delete",
    "do", "else", "export", "extends", "finally", "for", "function", "if", "import", "in",
    "instanceof", "let", "new", "return", "super", "switch", "this", "throw", "try", "typeof",
    "var", "void", "while", "with", "yield", "await", "async", "true", "false", "null", "undefined",
  ],
  typescript: [
    "break", "case", "catch", "class", "const", "continue", "debugger", "default", "delete",
    "do", "else", "export", "extends", "finally", "for", "function", "if", "import", "in",
    "instanceof", "let", "new", "return", "super", "switch", "this", "throw", "try", "typeof",
    "var", "void", "while", "with", "yield", "await", "async", "true", "false", "null", "undefined",
    "interface", "type", "enum", "namespace", "module", "abstract", "implements", "private",
    "protected", "public", "readonly", "static", "keyof", "typeof", "infer", "as", "is",
  ],
  cpp: [
    "alignas", "alignof", "asm", "auto", "bool", "break", "case", "catch", "char", "class",
    "const", "constexpr", "const_cast", "continue", "default", "delete", "do", "double",
    "dynamic_cast", "else", "enum", "explicit", "export", "extern", "false", "float", "for",
    "friend", "goto", "if", "inline", "int", "long", "mutable", "namespace", "new", "noexcept",
    "nullptr", "operator", "or", "private", "protected", "public", "register", "reinterpret_cast",
    "return", "short", "signed", "sizeof", "static", "static_assert", "static_cast", "struct",
    "switch", "template", "this", "thread_local", "throw", "true", "try", "typedef", "typeid",
    "typename", "union", "unsigned", "using", "virtual", "void", "volatile", "wchar_t", "while",
    "include", "define", "ifdef", "ifndef", "endif", "pragma",
  ],
  java: [
    "abstract", "assert", "break", "case", "catch", "class", "continue", "default", "do", "else",
    "enum", "extends", "final", "finally", "for", "if", "implements", "import", "instanceof",
    "interface", "new", "package", "private", "protected", "public", "return", "static", "super",
    "switch", "synchronized", "this", "throw", "throws", "transient", "try", "void", "volatile",
    "while", "true", "false", "null", "strictfp", "native", "synchronized",
  ],
  rust: [
    "as", "async", "await", "break", "const", "continue", "crate", "dyn", "else", "enum",
    "extern", "false", "fn", "for", "if", "impl", "in", "let", "loop", "match", "mod", "move",
    "mut", "pub", "ref", "return", "self", "Self", "static", "struct", "super", "trait", "true",
    "type", "unsafe", "use", "where", "while", "async", "await", "macro", "pub",
  ],
  sql: [
    "select", "from", "where", "insert", "into", "update", "delete", "create", "drop", "alter",
    "table", "index", "view", "database", "grant", "revoke", "commit", "rollback", "begin",
    "end", "declare", "set", "join", "left", "right", "inner", "outer", "on", "and", "or", "not",
    "in", "like", "is", "null", "between", "exists", "group", "by", "having", "order", "limit",
    "offset", "union", "all", "any", "some", "case", "when", "then", "else", "end", "primary",
    "key", "foreign", "references", "constraint", "default", "unique", "check", "as", "asc",
    "desc", "true", "false", "null",
  ],
  html: [
    "DOCTYPE", "html", "head", "body", "title", "meta", "link", "script", "style", "div", "span",
    "a", "img", "p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "table", "tr", "td",
    "th", "thead", "tbody", "form", "input", "button", "select", "option", "textarea", "label",
    "class", "id", "src", "href", "alt", "type", "value", "name",
  ],
  css: [
    "color", "background", "margin", "padding", "border", "font", "width", "height", "display",
    "position", "top", "right", "bottom", "left", "z-index", "overflow", "float", "clear", "align",
    "justify", "flex", "grid", "margin-top", "margin-right", "margin-bottom", "margin-left",
    "padding-top", "padding-right", "padding-bottom", "padding-left", "border-top", "border-right",
    "border-bottom", "border-left", "font-size", "font-weight", "font-family", "text-align",
    "text-decoration", "text-transform", "line-height", "letter-spacing", "opacity", "visibility",
    "cursor", "outline", "box-shadow", "border-radius", "transition", "transform", "animation",
    "important",
  ],
} as const;

export const LANGUAGES: Record<LanguageId, LanguageMeta> = {
  python: { id: "python", label: "Python", extensions: [".py"], aceMode: "python", sample: "def hello():\n    print(\"Hello, AQVERA!\")\n\nif __name__ == \"__main__\":\n    hello()\n" },
  javascript: { id: "javascript", label: "JavaScript", extensions: [".js", ".mjs"], aceMode: "javascript", sample: "function hello() {\n  console.log(\"Hello, AQVERA!\");\n}\n\nhello();\n" },
  typescript: { id: "typescript", label: "TypeScript", extensions: [".ts", ".tsx"], aceMode: "typescript", sample: "function hello(name: string): void {\n  console.log(`Hello, ${name}!`);\n}\n\nhello(\"AQVERA\");\n" },
  cpp: { id: "cpp", label: "C++", extensions: [".cpp", ".cc", ".cxx", ".h", ".hpp"], aceMode: "cpp", sample: "#include <iostream>\n\nint main() {\n  std::cout << \"Hello, AQVERA!\" << std::endl;\n  return 0;\n}\n" },
  java: { id: "java", label: "Java", extensions: [".java"], aceMode: "java", sample: "public class Hello {\n  public static void main(String[] args) {\n    System.out.println(\"Hello, AQVERA!\");\n  }\n}\n" },
  rust: { id: "rust", label: "Rust", extensions: [".rs"], aceMode: "rust", sample: "fn main() {\n    println!(\"Hello, AQVERA!\");\n}\n" },
  sql: { id: "sql", label: "SQL", extensions: [".sql"], aceMode: "sql", sample: "SELECT id, name\nFROM students\nWHERE active = true\nORDER BY name;\n" },
  html: { id: "html", label: "HTML", extensions: [".html", ".htm"], aceMode: "html", sample: "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n  <meta charset=\"UTF-8\">\n  <title>AQVERA</title>\n</head>\n<body>\n  <h1>Hello, AQVERA!</h1>\n</body>\n</html>\n" },
  css: { id: "css", label: "CSS", extensions: [".css"], aceMode: "css", sample: "body {\n  font-family: system-ui, sans-serif;\n  color: var(--ink);\n}\n" },
} as const;

export function languageForExtension(filename: string): LanguageId | null {
  const ext = filename.slice(filename.lastIndexOf(".")).toLowerCase();
  for (const lang of Object.values(LANGUAGES)) {
    if (lang.extensions.includes(ext)) return lang.id;
  }
  return null;
}

export function languageForId(id: string): LanguageId | null {
  return Object.keys(LANGUAGES).includes(id) ? (id as LanguageId) : null;
}

/* ----------------------------------------------------------------
   Syntax highlighting tokenizer.
   Produces an array of { text, token } spans for a single line.
   ---------------------------------------------------------------- */

type Token = { text: string; kind: "keyword" | "string" | "comment" | "number" | "function" | "type" | "operator" | "tag" | "attr" | "builtin" | "plain" };

const WORD_CHARS = /[A-Za-z0-9_$]/;
function isIdentStart(ch: string): boolean {
  return /[A-Za-z_$]/.test(ch);
}

function tokenizeLine(line: string, language: LanguageId): Token[] {
  const tokens: Token[] = [];
  const keywords = new Set(KEYWORDS[language]);
  const i = line.length;
  let pos = 0;

  const push = (text: string, kind: Token["kind"]) => {
    if (text.length > 0) tokens.push({ text, kind });
  };

  while (pos < i) {
    const ch = line[pos];

    // Whitespace
    if (ch === " " || ch === "\t") {
      let end = pos;
      while (end < i && (line[end] === " " || line[end] === "\t")) end += 1;
      push(line.slice(pos, end), "plain");
      pos = end;
      continue;
    }

    // Line comment
    if (language !== "html" && language !== "css") {
      if (language === "python" && ch === "#") {
        push(line.slice(pos), "comment");
        break;
      }
      if (ch === "/" && pos + 1 < i && line[pos + 1] === "/") {
        push(line.slice(pos), "comment");
        break;
      }
      if (ch === "/" && pos + 1 < i && line[pos + 1] === "*") {
        let end = pos + 2;
        while (end < i && !(line[end] === "*" && end + 1 < i && line[end + 1] === "/")) end += 1;
        end = Math.min(i, end + 2);
        push(line.slice(pos, end), "comment");
        pos = end;
        continue;
      }
    }

    // HTML comments
    if (language === "html" && ch === "<" && pos + 3 < i && line.slice(pos, pos + 4) === "<!--") {
      let end = pos + 4;
      while (end < i && !(line[end] === "-" && end + 2 < i && line.slice(end, end + 3) === "-->")) end += 1;
      end = Math.min(i, end + 3);
      push(line.slice(pos, end), "comment");
      pos = end;
      continue;
    }

    // Strings (single/double/backtick)
    if (ch === '"' || ch === "'" || ch === "`") {
      const quote = ch;
      let end = pos + 1;
      while (end < i && line[end] !== quote) {
        if (line[end] === "\\") end += 1; // skip escaped char
        end += 1;
      }
      end = Math.min(i, end + 1);
      push(line.slice(pos, end), "string");
      pos = end;
      continue;
    }

    // HTML tags
    if (language === "html" && ch === "<") {
      let end = pos + 1;
      while (end < i && line[end] !== ">") end += 1;
      end = Math.min(i, end + 1);
      const tag = line.slice(pos, end);
      const m = tag.match(/^<\/?([A-Za-z][A-Za-z0-9]*)/);
      push(tag, m ? "tag" : "operator");
      pos = end;
      continue;
    }

    // CSS property:value
    if (language === "css") {
      const m = line.slice(pos).match(/^([A-Za-z-]+)\s*:/);
      if (m) {
        push(m[1], "attr");
        pos += m[1].length;
        continue;
      }
    }

    // Numbers
    if (/[0-9]/.test(ch)) {
      let end = pos;
      while (end < i && (/[0-9.eE+\-xX]/.test(line[end]) || (line[end] === "." && /[0-9]/.test(line[end + 1] ?? "")))) end += 1;
      push(line.slice(pos, end), "number");
      pos = end;
      continue;
    }

    // Identifiers / keywords
    if (isIdentStart(ch)) {
      let end = pos;
      while (end < i && WORD_CHARS.test(line[end])) end += 1;
      const word = line.slice(pos, end);
      if (keywords.has(word)) push(word, "keyword");
      else if (language === "css" && word.charAt(0) === word.charAt(0).toLowerCase() && word.includes("-")) push(word, "type");
      else push(word, "plain");
      pos = end;
      continue;
    }

    // Operators / punctuation
    push(ch, "operator");
    pos += 1;
  }

  return tokens;
}

export function highlightLine(line: string, language: LanguageId): Token[] {
  return tokenizeLine(line, language);
}

export function highlightCode(code: string, language: LanguageId): Token[][] {
  return code.split("\n").map((line) => tokenizeLine(line, language));
}

export const DEFAULT_SETTINGS: EditorSettings = {
  theme: "aquvera-dark",
  fontSize: 13,
  tabSize: 2,
  insertSpaces: true,
  wordWrap: false,
  lineNumbers: true,
};
