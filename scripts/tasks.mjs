#!/usr/bin/env node
// Project-wide quality tasks that span the Python API and the React app.
//
//   npm run lint    ESLint + TypeScript (web) and Ruff lint/format check (api)
//   npm test        Vitest (web) and pytest (api)
//   npm run check   lint + test + migration check + production build
import { existsSync } from "node:fs";
import path from "node:path";
import { BACKEND, FRONTEND, SetupError, VENV_PY, c, fail, log, run } from "./lib.mjs";

const task = process.argv[2];
const node = process.execPath;
const bin = (pkg, file) => path.join(FRONTEND, "node_modules", pkg, file);

function requireSetup() {
  if (!existsSync(VENV_PY) || !existsSync(path.join(FRONTEND, "node_modules"))) {
    throw new SetupError("Dependencies are not installed yet.", "Run: npm run setup");
  }
}

const steps = {
  lintWeb: () => {
    log.step("ESLint");
    run(node, [bin("eslint", "bin/eslint.js"), "."], { cwd: FRONTEND, label: "ESLint" });
    log.step("TypeScript");
    run(node, [bin("typescript", "bin/tsc"), "-b", "--noEmit"], { cwd: FRONTEND, label: "TypeScript" });
  },
  lintApi: () => {
    log.step("Ruff");
    run(VENV_PY, ["-m", "ruff", "check", "."], { cwd: BACKEND, label: "Ruff lint" });
    run(VENV_PY, ["-m", "ruff", "format", "--check", "."], { cwd: BACKEND, label: "Ruff format check" });
  },
  testWeb: () => {
    log.step("Vitest");
    run(node, [bin("vitest", "vitest.mjs"), "run"], { cwd: FRONTEND, label: "Vitest" });
  },
  testApi: () => {
    log.step("pytest");
    run(VENV_PY, ["-m", "pytest", "-q"], { cwd: BACKEND, label: "pytest" });
  },
  migrations: () => {
    log.step("Migration check");
    run(VENV_PY, ["manage.py", "makemigrations", "--check", "--dry-run"], {
      cwd: BACKEND, label: "Migration check", env: { INFYRO_ALLOW_INSECURE_KEY: "1" },
    });
  },
  build: () => {
    log.step("Production build");
    run(node, [bin("typescript", "bin/tsc"), "-b"], { cwd: FRONTEND, label: "TypeScript build" });
    run(node, [bin("vite", "bin/vite.js"), "build"], { cwd: FRONTEND, label: "Vite build" });
  },
};

const plans = {
  lint: ["lintWeb", "lintApi"],
  test: ["testWeb", "testApi"],
  check: ["lintWeb", "lintApi", "migrations", "testWeb", "testApi", "build"],
};

try {
  if (!plans[task]) throw new SetupError(`Unknown task "${task}".`, `Use one of: ${Object.keys(plans).join(", ")}`);
  requireSetup();
  for (const s of plans[task]) steps[s]();
  log.ok(c.bold(`${task}: all passed`));
} catch (err) {
  fail(err);
}
