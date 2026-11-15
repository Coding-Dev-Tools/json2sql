const test = require("node:test");
const assert = require("node:assert");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

test("smoke: package main entry exists and parses", () => {
  const pkg = require(path.join(__dirname, "..", "package.json"));
  assert.ok(pkg.name, "package.json has a name");
  const main = pkg.main || "index.js";
  const cli = pkg.bin ? Object.values(pkg.bin)[0] : null;
  const entry = cli || main;
  if (fs.existsSync(path.join(__dirname, "..", entry))) {
    assert.doesNotThrow(
      () => execFileSync("node", ["--check", entry], { stdio: "ignore" }),
      `${entry} must be valid JavaScript`
    );
  }
});

test("smoke: required repo files present", () => {
  const root = path.join(__dirname, "..");
  for (const f of ["package.json", "README.md", "LICENSE"]) {
    assert.ok(fs.existsSync(path.join(root, f)), `${f} must exist`);
  }
});

test("smoke: README documents supported install paths only", () => {
  const readmePath = path.join(__dirname, "..", "README.md");
  assert.ok(fs.existsSync(readmePath), "README.md must exist");

  const readme = fs.readFileSync(readmePath, "utf8");
  const lines = readme.split(/\r?\n/);

  const installStart = lines.findIndex((line) => /^##\s+Install(?:ation)?\s*$/i.test(line));
  assert.notStrictEqual(installStart, -1, "README must have an Install section");
  const nextHeading = lines.findIndex(
    (line, index) => index > installStart && /^##\s+/.test(line)
  );
  const installSection = lines
    .slice(installStart + 1, nextHeading === -1 ? undefined : nextHeading)
    .join("\n");

  assert.match(
    installSection,
    /pip install (?:json2sql-cli|git\+https:\/\/github\.com\/Coding-Dev-Tools\/json2sql(?:\.git)?)/,
    "README Install section must document `pip install json2sql-cli` (or the documented git fallback)"
  );
  assert.match(
    installSection,
    /\bjson2sql-cli\b/,
    "README Install section must name the json2sql-cli package"
  );

  for (const [needle, label] of [
    ["brew tap ", "Homebrew tap"],
    ["scoop bucket add ", "Scoop bucket"],
  ]) {
    assert.ok(installSection.includes(needle), `README must document ${label}`);
  }

  const fencedBlocks = [
    ...readme.matchAll(/^```[^\n]*\n([\s\S]*?)^```[ \t]*$/gm),
  ].map((match) => match[1]);

  const forbiddenNpmUsage = [
    [
      /\bnpm\s+(?:-{1,2}[A-Za-z][\w-]*\s+)*(?:install|i|add|exec|x|dlx)\b[^\n]*\bjson2sql(?:-cli)?(?![\w.-])/i,
      "npm",
    ],
    [/\bnpx\b[^\n]*\bjson2sql(?:-cli)?(?![\w.-])/i, "npx"],
    [
      /\b(?:pnpm|yarn)\s+(?:-{1,2}[A-Za-z][\w-]*\s+)*(?:add|global\s+add|dlx)\b[^\n]*\bjson2sql(?:-cli)?(?![\w.-])/i,
      "pnpm/yarn",
    ],
  ];

  const sources = fencedBlocks.map((block, index) => [
    `README.md fenced code block ${index + 1}`,
    block,
  ]);
  for (const [sourceName, source] of sources) {
    for (const [pattern, runner] of forbiddenNpmUsage) {
      assert.ok(
        !pattern.test(source),
        `${sourceName} must not use \`${runner}\` to install or run json2sql: npm \`json2sql\` is an unrelated third-party package and this project publishes no npm package`
      );
    }
  }
});
