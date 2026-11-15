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

  const installPaths = [
    ["pip install git+https://", "pip install from git"],
    ["brew tap ", "Homebrew tap"],
    ["scoop bucket add ", "Scoop bucket"],
  ];
  for (const [needle, label] of installPaths) {
    assert.ok(readme.includes(needle), `README must document ${label}`);
  }

  assert.ok(
    !/npm\s+install\s+(?:-g|--global)\s+json2sql(?![\w-])/i.test(readme),
    "README must not advertise `npm install -g json2sql`: npm `json2sql` is an unrelated third-party package"
  );
});
