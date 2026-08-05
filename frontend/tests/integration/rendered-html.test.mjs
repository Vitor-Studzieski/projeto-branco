import assert from "node:assert/strict";
import { once } from "node:events";
import { spawn } from "node:child_process";
import test from "node:test";

const projectRoot = new URL("../..", import.meta.url);
const port = 4317;
const baseUrl = `http://127.0.0.1:${port}`;
let server;

async function waitForServer() {
  const deadline = Date.now() + 15_000;

  while (Date.now() < deadline) {
    try {
      const response = await fetch(`${baseUrl}/login`, { redirect: "manual" });
      if (response.status < 500) return;
    } catch {
      // O processo ainda está inicializando.
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }

  throw new Error("O servidor Next.js não ficou pronto em 15 segundos.");
}

test.before(async () => {
  const npmCommand = process.platform === "win32" ? "npm.cmd" : "npm";
  server = spawn(
    npmCommand,
    ["run", "start", "--", "--hostname", "127.0.0.1", "--port", String(port)],
    {
      cwd: projectRoot,
      env: { ...process.env },
      stdio: ["ignore", "pipe", "pipe"],
    },
  );

  const startupError = new Promise((_, reject) => {
    server.once("error", reject);
    server.once("exit", (code) => {
      if (code !== null && code !== 0) {
        reject(new Error(`O servidor Next.js encerrou com código ${code}.`));
      }
    });
  });

  await Promise.race([waitForServer(), startupError]);
});

test.after(async () => {
  if (!server) return;
  server.kill("SIGTERM");
  await once(server, "exit").catch(() => undefined);
});

test("server-renders the public login screen", async () => {
  const response = await fetch(`${baseUrl}/login`);
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /^text\/html\b/i);

  const html = await response.text();
  assert.match(html, /<title>Controle de Embalagens · Rotisseria<\/title>/i);
  assert.match(html, /Entrar na sua operação/);
  assert.match(html, /As contas são gerenciadas pelo Supabase Auth/);
  assert.doesNotMatch(html, /Your site is taking shape|Codex is building the first version/);
});

test("protects the dashboard when there is no authenticated session", async () => {
  const response = await fetch(`${baseUrl}/`, { redirect: "manual" });

  assert.ok([301, 302, 303, 307, 308].includes(response.status));
  assert.match(response.headers.get("location") ?? "", /\/login/);
});

test("keeps the initial setup screen public", async () => {
  const response = await fetch(`${baseUrl}/setup`);

  assert.equal(response.status, 200);
  assert.match(await response.text(), /Criar gerente inicial/);
});
