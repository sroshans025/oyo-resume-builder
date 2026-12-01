// Shared helpers for the dev/start/task scripts. No dependencies beyond Node itself.
import { spawn, spawnSync } from "node:child_process";
import { createHash, randomBytes } from "node:crypto";
import { existsSync, readFileSync, writeFileSync, copyFileSync } from "node:fs";
import net from "node:net";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
export const BACKEND = path.join(ROOT, "backend");
export const FRONTEND = path.join(ROOT, "frontend");
export const IS_WIN = process.platform === "win32";
export const VENV = path.join(BACKEND, ".venv");
export const VENV_PY = IS_WIN ? path.join(VENV, "Scripts", "python.exe") : path.join(VENV, "bin", "python");
export const ENV_FILE = path.join(BACKEND, ".env");

const useColor = process.stdout.isTTY && !process.env.NO_COLOR;
const paint = (code) => (s) => (useColor ? `\x1b[${code}m${s}\x1b[0m` : String(s));
export const c = {
  bold: paint("1"), dim: paint("2"), red: paint("31"), green: paint("32"), yellow: paint("33"),
  blue: paint("34"), magenta: paint("35"), cyan: paint("36"),
};

export const log = {
  step: (msg) => console.log(`${c.cyan("›")} ${msg}`),
  ok: (msg) => console.log(`${c.green("✓")} ${msg}`),
  warn: (msg) => console.log(`${c.yellow("!")} ${msg}`),
  info: (msg) => console.log(`  ${c.dim(msg)}`),
};

export class SetupError extends Error {
  constructor(message, hint) {
    super(message);
    this.hint = hint;
  }
}

export function fail(err) {
  console.error(`\n${c.red("✗")} ${c.bold(err.message)}`);
  if (err.hint) console.error(`  ${err.hint.split("\n").join("\n  ")}`);
  if (!(err instanceof SetupError)) console.error(c.dim(err.stack ?? ""));
  process.exit(1);
}

/** Runs a command synchronously with inherited output; throws SetupError on failure. */
export function run(cmd, args, { cwd = ROOT, env, label, quiet = false } = {}) {
  const res = spawnSync(cmd, args, {
    cwd,
    env: { ...process.env, ...env },
    stdio: quiet ? "pipe" : "inherit",
    shell: false,
    encoding: "utf8",
  });
  if (res.error) throw new SetupError(`${label ?? cmd} could not start: ${res.error.message}`);
  if (res.status !== 0) {
    const detail = quiet ? `\n${(res.stderr || res.stdout || "").trim().split("\n").slice(-15).join("\n")}` : "";
    throw new SetupError(`${label ?? [cmd, ...args].join(" ")} failed (exit ${res.status}).${detail}`);
  }
  return res;
}

/** npm is a .cmd shim on Windows, which needs a shell to launch. */
export function npm(args, opts = {}) {
  if (IS_WIN) return run("cmd.exe", ["/d", "/s", "/c", "npm", ...args], opts);
  return run("npm", args, opts);
}

export function hashFiles(files) {
  const h = createHash("sha256");
  for (const f of files) h.update(existsSync(f) ? readFileSync(f) : `missing:${f}`);
  return h.digest("hex").slice(0, 16);
}

export function readStamp(file) {
  try {
    return readFileSync(file, "utf8").trim();
  } catch {
    return "";
  }
}

/** Finds a Python ≥ 3.10 interpreter (skipping the Windows Store alias stub). */
export function findPython() {
  const candidates = [
    process.env.PYTHON && [process.env.PYTHON],
    IS_WIN && ["py", "-3"],
    ["python3"],
    ["python"],
  ].filter(Boolean);
  for (const [cmd, ...pre] of candidates) {
    const res = spawnSync(cmd, [...pre, "-c", "import sys; print('%d.%d.%d' % sys.version_info[:3])"], { encoding: "utf8" });
    if (res.status === 0) {
      const version = res.stdout.trim();
      const [maj, min] = version.split(".").map(Number);
      if (maj === 3 && min >= 10) return { cmd, pre, version };
    }
  }
  throw new SetupError(
    "Python 3.10 or newer was not found.",
    "Install Python from https://www.python.org/downloads/ (tick “Add python.exe to PATH” on Windows),\nor set the PYTHON environment variable to its full path, then run the command again.",
  );
}

export function parseEnv(file) {
  const out = {};
  if (!existsSync(file)) return out;
  for (const raw of readFileSync(file, "utf8").split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#") || !line.includes("=")) continue;
    const i = line.indexOf("=");
    out[line.slice(0, i).trim()] = line.slice(i + 1).replace(/\s+#.*$/, "").trim().replace(/^["']|["']$/g, "");
  }
  return out;
}

/** Creates backend/.env from the example with a freshly generated secret key. */
export function ensureEnvFile() {
  if (existsSync(ENV_FILE)) return false;
  const example = path.join(BACKEND, ".env.example");
  copyFileSync(example, ENV_FILE);
  const secret = randomBytes(36).toString("base64url");
  const text = readFileSync(ENV_FILE, "utf8").replace(/^DJANGO_SECRET_KEY=.*$/m, `DJANGO_SECRET_KEY=${secret}`);
  writeFileSync(ENV_FILE, text);
  return true;
}

function canListen(port, host) {
  return new Promise((resolve) => {
    const srv = net.createServer();
    srv.once("error", (err) => {
      // A host this machine doesn't have (e.g. no IPv6) can't be occupied either.
      resolve(err.code === "EADDRNOTAVAIL" || err.code === "EAFNOSUPPORT");
    });
    srv.once("listening", () => srv.close(() => resolve(true)));
    srv.listen(port, host);
  });
}

/** A port is free only if nothing holds it on IPv4 or IPv6 — "localhost" may resolve to either. */
export async function portFree(port) {
  for (const host of ["127.0.0.1", "::1", "0.0.0.0", "::"]) {
    if (!(await canListen(port, host))) return false;
  }
  return true;
}

export async function freePort(preferred, avoid = []) {
  for (let p = preferred; p < preferred + 50; p++) {
    if (!avoid.includes(p) && (await portFree(p))) return p;
  }
  throw new SetupError(`No free port found near ${preferred}.`, "Close other development servers and try again.");
}

export async function waitFor(url, { timeoutMs = 90_000, child } = {}) {
  const until = Date.now() + timeoutMs;
  while (Date.now() < until) {
    if (child && child.exitCode !== null) return false;
    try {
      const res = await fetch(url, { signal: AbortSignal.timeout(2000) });
      if (res.status < 500) return true;
    } catch {
      /* not up yet */
    }
    await new Promise((r) => setTimeout(r, 400));
  }
  return false;
}

/** Long-running child with prefixed, coloured output and tree-kill on shutdown. */
export function startService(name, color, cmd, args, { cwd, env } = {}) {
  const child = spawn(cmd, args, {
    cwd,
    env: { ...process.env, PYTHONUNBUFFERED: "1", FORCE_COLOR: "1", ...env },
    stdio: ["ignore", "pipe", "pipe"],
    detached: !IS_WIN,
  });
  const prefix = color(`${name.padEnd(6)}│`);
  const pipe = (stream) => {
    let buf = "";
    stream.on("data", (chunk) => {
      buf += chunk.toString();
      const lines = buf.split(/\r?\n/);
      buf = lines.pop() ?? "";
      for (const line of lines) if (line.trim()) console.log(`${prefix} ${line}`);
    });
  };
  pipe(child.stdout);
  pipe(child.stderr);
  child.serviceName = name;
  return child;
}

export function stopService(child) {
  if (!child || child.exitCode !== null) return;
  try {
    if (IS_WIN) spawnSync("taskkill", ["/pid", String(child.pid), "/T", "/F"], { stdio: "ignore" });
    else process.kill(-child.pid, "SIGTERM");
  } catch {
    /* already gone */
  }
}
