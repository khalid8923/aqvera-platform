import { test, assert, assertEquals } from "./harness.ts";
import {
  LANGUAGES,
  languageForExtension,
  languageForId,
  highlightLine,
  highlightCode,
  DEFAULT_SETTINGS,
} from "../languages.ts";
import type { LanguageId } from "../types.ts";

test("LANGUAGES covers all 9 required languages", () => {
  const expected: LanguageId[] = [
    "python", "javascript", "typescript", "cpp", "java", "rust", "sql", "html", "css",
  ];
  for (const lang of expected) {
    assert(LANGUAGES[lang] !== undefined, `missing ${lang}`);
    assert(LANGUAGES[lang].label.length > 0);
    assert(LANGUAGES[lang].extensions.length > 0);
    assert(LANGUAGES[lang].sample.length > 0);
  }
});

test("languageForExtension maps file extensions", () => {
  assertEquals(languageForExtension("main.py"), "python");
  assertEquals(languageForExtension("app.ts"), "typescript");
  assertEquals(languageForExtension("app.tsx"), "typescript");
  assertEquals(languageForExtension("main.cpp"), "cpp");
  assertEquals(languageForExtension("Main.java"), "java");
  assertEquals(languageForExtension("main.rs"), "rust");
  assertEquals(languageForExtension("query.sql"), "sql");
  assertEquals(languageForExtension("index.html"), "html");
  assertEquals(languageForExtension("style.css"), "css");
  assertEquals(languageForExtension("README"), null);
  assertEquals(languageForExtension("data.unknown"), null);
});

test("languageForId validates ids", () => {
  assertEquals(languageForId("python"), "python");
  assertEquals(languageForId("rust"), "rust");
  assertEquals(languageForId("notalang"), null);
});

test("highlightLine produces tokens", () => {
  const tokens = highlightLine("def hello():", "python");
  assert(tokens.length > 0);
  const kinds = tokens.map((t) => t.kind);
  assert(kinds.includes("keyword"), "def should be keyword");
});

test("highlightLine highlights strings and comments", () => {
  const py = highlightLine("name = \"AQVERA\"  # comment", "python");
  const kinds = py.map((t) => t.kind);
  assert(kinds.includes("string"));
  assert(kinds.includes("comment"));

  const js = highlightLine("// a comment", "javascript");
  assert(js.some((t) => t.kind === "comment"));
});

test("highlightLine html tags", () => {
  const html = highlightLine("<div class=\"x\">hi</div>", "html");
  assert(html.some((t) => t.kind === "tag"));
});

test("highlightCode returns per-line tokens", () => {
  const lines = highlightCode("a = 1\nb = 2", "python");
  assertEquals(lines.length, 2);
  assert(lines[0].length > 0);
  assert(lines[1].length > 0);
});

test("DEFAULT_SETTINGS has required fields", () => {
  assertEquals(DEFAULT_SETTINGS.theme, "aquvera-dark");
  assert(typeof DEFAULT_SETTINGS.fontSize === "number");
  assert(typeof DEFAULT_SETTINGS.tabSize === "number");
  assert(typeof DEFAULT_SETTINGS.insertSpaces === "boolean");
});
