#!/usr/bin/env node
// One-command local environment for AI Resume Builder (Infyro).
//
//   npm run dev            set up whatever is missing, then start API + web app (hot reload)
//   npm run setup          only install/verify dependencies, .env and database
//   npm start              production build of the web app served with the API (no hot reload)
//
// Flags: --seed (re-create the demo account)  --no-seed  --skip-install
import { existsSync, writeFileSync } from "node:fs";
import path from "node:path";
import {
  BACKEND, ENV_FILE, FRONTEND, IS_WIN, SetupError, VENV, VENV_PY, c, ensureEnvFile, fail, findPython,
  freePort, hashFiles, log, npm, parseEnv, readStamp, run, startService, stopService, waitFor,
} from "./lib.mjs";

const args = new Set(process.argv.slice(2));
const PROD = args.has("--prod");
const SETUP_ONLY = args.has("--setup-only");

function checkNode() {
  const major = Number(process.versions.node.split(".")[0]);
  if (major < 18) {
    throw new SetupError(`Node.js ${process.versions.node} is too old.`, "Install Node.js 20 or newer from https://nodejs.org/.");
  }
  log.ok(`Node.js ${process.versions.node}`);
}

function setupBackend() {
  const py = findPython();
  log.ok(`Python ${py.version}`);
  if (!existsSync(VENV_PY)) {
    log.step("Creating Python virtual environment (backend/.venv)…");
    run(py.cmd, [...py.pre, "-m", "venv", VENV], { label: "Creating the virtual environment" });
  }
  const reqs = ["requirements.txt", "requirements-dev.txt"].map((f) => path.join(BACKEND, f));
  const stampFile = path.join(VENV, ".infyro-deps");
  const want = hashFiles(reqs);
  if (args.has("--skip-install") && readStamp(stampFile)) return;
  if (readStamp(stampFile) !== want) {
    log.step("Installing backend dependencies (first run takes a minute)…");
    run(VENV_PY, ["-m", "pip", "install", "--disable-pip-version-check", "-q", "--upgrade", "pip"], {
      label: "Upgrading pip", quiet: true,
    });
    // --prefer-binary avoids compiling packages such as lxml from source when a
    // brand-new release has no wheel yet for this platform.
    run(VENV_PY, ["-m", "pip", "install", "--disable-pip-version-check", "-q", "--prefer-binary", "-r", reqs[1]], {
      cwd: BACKEND, label: "Installing backend dependencies",
    });
    writeFileSync(stampFile, want);
    log.ok("Backend dependencies installed");
  } else {
    log.ok("Backend dependencies up to date");
  }
}

function setupFrontend() {
  const lock = path.join(FRONTEND, "package-lock.json");
  const stampFile = path.join(FRONTEND, "node_modules", ".infyro-deps");
  const want = hashFiles([lock, path.join(FRONTEND, "package.json")]);
  if (args.has("--skip-install") && existsSync(path.join(FRONTEND, "node_modules"))) return;
  if (readStamp(stampFile) !== want) {
    log.step("Installing frontend dependencies…");
    npm(["install", "--no-audit", "--no-fund", "--loglevel=error"], { cwd: FRONTEND, label: "npm install" });
    writeFileSync(stampFile, want);
    log.ok("Frontend dependencies installed");
  } else {
    log.ok("Frontend dependencies up to date");
  }
}

function checkEnv() {
  if (ensureEnvFile()) log.ok("Created backend/.env from .env.example (with a generated secret key)");
  const env = parseEnv(ENV_FILE);
  const notes = [];
  if (!/^(1|true|yes|on)$/i.test(env.DJANGO_DEBUG ?? "") && !PROD) {
    log.warn("DJANGO_DEBUG is off in backend/.env — set DJANGO_DEBUG=1 for local development.");
  }
  if (!env.DJANGO_SECRET_KEY || env.DJANGO_SECRET_KEY.startsWith("change-me")) {
    throw new SetupError("DJANGO_SECRET_KEY is not set in backend/.env.", "Delete backend/.env and run again to generate one, or set it yourself.");
  }
  const ai = (env.AI_PROVIDER || "offline").toLowerCase();
  if (ai !== "offline") {
    log.warn(`AI_PROVIDER=${ai} is not a built-in provider — the offline assistant will be used.`);
  }
  const ml = /^(1|true|yes|on)$/i.test(env.ML_ENABLED ?? "0");
  notes.push("Writing help: built-in offline assistant (no external AI service)");
  notes.push(`In-house models: ${ml ? `on (${env.ML_MODELS || "gated"}) — train with: cd backend && python -m ml.train all` : "off (ML_ENABLED=0)"}`);
  notes.push(`Database: ${env.DATABASE_URL ? env.DATABASE_URL.replace(/\/\/[^@]*@/, "//***@") : "SQLite (backend/db.sqlite3)"}`);
  const broker = env.CELERY_BROKER_URL && !/^(1|true|yes|on)$/i.test(env.CELERY_TASK_ALWAYS_EAGER ?? "0");
  notes.push(`Background jobs: ${broker ? "Celery worker (Redis)" : "in-process (no Redis needed)"}`);
  return { env, notes, broker };
}

function migrate(env) {
  const firstRun = !env.DATABASE_URL && !existsSync(path.join(BACKEND, "db.sqlite3"));
  log.step("Applying database migrations…");
  try {
    run(VENV_PY, ["manage.py", "migrate", "--noinput"], { cwd: BACKEND, label: "Database migration", quiet: true });
  } catch (err) {
    throw new SetupError(
      err.message,
      env.DATABASE_URL
        ? "Check that PostgreSQL is running and DATABASE_URL in backend/.env is correct\n(or remove DATABASE_URL to use SQLite)."
        : "Fix the error above, then run the command again.",
    );
  }
  log.ok("Database ready");
  if ((firstRun && !args.has("--no-seed")) || args.has("--seed")) {
    run(VENV_PY, ["manage.py", "seed_demo"], { cwd: BACKEND, label: "Creating the demo account", quiet: true });
    log.ok("Demo account created (demo@infyro.local / Demo-Account-2026)");
  }
}

function banner({ webUrl, apiUrl, notes }) {
  const line = c.dim("─".repeat(58));
  console.log(`\n${line}`);
  console.log(`  ${c.bold("AI Resume Builder is running")}  ${c.dim(PROD ? "(production build)" : "(development, hot reload)")}`);
  console.log(line);
  console.log(`  ${c.bold("App")}        ${c.cyan(webUrl)}`);
  console.log(`  ${c.bold("API")}        ${apiUrl}/api/`);
  console.log(`  ${c.bold("API docs")}   ${apiUrl}/api/docs/`);
  console.log(`  ${c.bold("Demo login")} demo@infyro.local  ·  Demo-Account-2026`);
  for (const n of notes) console.log(`  ${c.dim(n)}`);
  console.log(line);
  console.log(`  ${c.dim("Emails (password resets, reminders) print in the api log.  Ctrl+C to stop.")}\n`);
}

async function main() {
  console.log(`\n${c.bold("AI Resume Builder")} ${c.dim("by Infyro · local environment")}\n`);
  checkNode();
  setupBackend();
  setupFrontend();
  const { env, notes, broker } = checkEnv();
  migrate(env);
  if (SETUP_ONLY) {
    log.ok("Setup complete. Start everything with: npm run dev");
    return;
  }

  const apiPort = await freePort(Number(process.env.API_PORT) || 8000);
  const webPort = await freePort(Number(process.env.WEB_PORT) || (PROD ? 4173 : 5173), [apiPort]);
  const apiUrl = `http://127.0.0.1:${apiPort}`;
  const webUrl = `http://localhost:${webPort}`;
  const vite = path.join(FRONTEND, "node_modules", "vite", "bin", "vite.js");

  if (PROD) {
    log.step("Building the web app…");
    run(process.execPath, [vite, "build"], { cwd: FRONTEND, label: "Frontend build", quiet: true });
    log.ok("Web app built");
  }

  const services = [];
  let stopping = false;
  const shutdown = (code = 0) => {
    if (stopping) return;
    stopping = true;
    console.log(c.dim("\nStopping services…"));
    services.forEach(stopService);
    setTimeout(() => process.exit(code), 300);
  };
  process.on("SIGINT", () => shutdown(0));
  process.on("SIGTERM", () => shutdown(0));

  const apiEnv = { FRONTEND_URL: webUrl, DJANGO_ALLOWED_HOSTS: env.DJANGO_ALLOWED_HOSTS || "localhost,127.0.0.1" };
  const api = startService("api", c.magenta, VENV_PY, ["manage.py", "runserver", `127.0.0.1:${apiPort}`, ...(PROD ? ["--noreload"] : [])], {
    cwd: BACKEND, env: apiEnv,
  });
  services.push(api);
  const web = startService(
    "web",
    c.blue,
    process.execPath,
    [vite, ...(PROD ? ["preview"] : []), "--port", String(webPort), "--strictPort", "--host", "localhost"],
    { cwd: FRONTEND, env: { VITE_API_PROXY: apiUrl } },
  );
  services.push(web);
  if (broker) {
    const celeryArgs = ["-m", "celery", "-A", "infyro", "worker", "--loglevel=INFO", ...(IS_WIN ? ["--pool=solo"] : [])];
    services.push(startService("worker", c.yellow, VENV_PY, celeryArgs, { cwd: BACKEND }));
  }
  for (const s of services) {
    s.on("exit", (code) => {
      if (!stopping) {
        console.error(`\n${c.red("✗")} The ${s.serviceName} process stopped unexpectedly (exit ${code}). See its log above.`);
        shutdown(1);
      }
    });
  }

  const [apiUp, webUp] = await Promise.all([
    waitFor(`${apiUrl}/api/health/`, { child: api }),
    waitFor(webUrl, { child: web }),
  ]);
  if (stopping) return;
  if (!apiUp || !webUp) {
    console.error(`\n${c.red("✗")} ${!apiUp ? "The API" : "The web app"} did not become ready in time. See the log above.`);
    shutdown(1);
    return;
  }
  banner({ webUrl, apiUrl, notes });
}

main().catch(fail);
