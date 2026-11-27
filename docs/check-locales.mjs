import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";

const content = new URL("./content/", import.meta.url);
const paths = (await readdir(content, { recursive: true }))
  .filter((path) => path.endsWith(".mdx"))
  // readdir returns backslash-separated paths on Windows.
  .map((path) => path.replaceAll("\\", "/"))
  .sort();
assert(paths.length > 0, "No documentation pages");
const chinese = paths.filter((path) => !path.endsWith(".en.mdx"));
const english = paths.filter((path) => path.endsWith(".en.mdx"));
assert.deepEqual(
  chinese.map((path) => path.replace(/\.mdx$/, "")).sort(),
  english.map((path) => path.replace(/\.en\.mdx$/, "")).sort(),
  "Every page must have both locales",
);

const output = new URL("./dist/", import.meta.url);
for (const path of chinese) {
  const route = path.replace(/(?:^|\/)index\.mdx$/, "/").replace(/\.mdx$/, "/").replace(/^\//, "");
  for (const [language, prefix, otherLanguage, otherPrefix] of [
    ["zh-TW", "", "en", "en/"],
    ["en", "en/", "zh-TW", ""],
  ]) {
    const page = await readFile(new URL(`${prefix}${route}index.html`, output), "utf8");
    assert.match(page, new RegExp(`<html[^>]* lang="${language}"`), path);
    const alternate = [...page.matchAll(/<link\b[^>]+>/g)].map(([tag]) => tag)
      .find((tag) => tag.includes('rel="alternate"') && tag.includes(`hreflang="${otherLanguage}"`));
    assert(
      alternate?.includes(`href="https://nolantw.github.io/cwa/${otherPrefix}${route}"`),
      `Missing ${otherLanguage} alternate for ${prefix}${route}`,
    );
  }
}
