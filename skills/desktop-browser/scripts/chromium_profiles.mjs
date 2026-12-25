#!/usr/bin/env node
import { readFileSync, writeFileSync, existsSync, mkdirSync } from "node:fs";
import { homedir, userInfo } from "node:os";
import { execFileSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { pruneCache, recordContext } from "./chromium_profile_cache.mjs";

const dir = process.env.CHROMIUM_PROFILE_DIR || join(homedir(), ".config/chromium");
const launcher = JSON.parse(process.env.BROWSER_LAUNCHER || '["chromium"]');
const NAVIGATE_WAIT_MS = 10000;
const port = readFileSync(join(dir, "DevToolsActivePort"), "utf8").split("\n")[0].trim();
const version = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json();
const cacheDir = join("/tmp", `chromium-profiles-${userInfo().username}`);
mkdirSync(cacheDir, { recursive: true, mode: 0o700 });
const cacheFile = join(cacheDir, version.webSocketDebuggerUrl.split("/").pop() + ".json");
const cache = existsSync(cacheFile) ? JSON.parse(readFileSync(cacheFile, "utf8")) : {};

const ws = new WebSocket(version.webSocketDebuggerUrl);
await new Promise((ok, bad) => { ws.onopen = ok; ws.onerror = bad; });
let seq = 0;
const waiting = new Map();
ws.onmessage = (m) => {
  const r = JSON.parse(m.data);
  if (r.id && waiting.has(r.id)) {
    const { ok, bad } = waiting.get(r.id);
    waiting.delete(r.id);
    r.error ? bad(new Error(r.error.message)) : ok(r.result);
  }
};
const send = (method, params = {}, sessionId) =>
  new Promise((ok, bad) => {
    const id = ++seq;
    waiting.set(id, { ok, bad });
    ws.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
  });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function pages() {
  return (await send("Target.getTargets")).targetInfos.filter((t) => t.type === "page");
}
const saveCache = () => writeFileSync(cacheFile, JSON.stringify(cache), { mode: 0o600 });

function profileDirs() {
  try { return Object.keys(JSON.parse(readFileSync(join(dir, "Local State"), "utf8")).profile.info_cache); }
  catch { return ["Default"]; }
}
const absolute = (url) =>
  url.startsWith("/") ? pathToFileURL(url).href
    : URL.canParse(url) && !/^[^/:]+:\d/.test(url) ? url : `http://${url}`;

async function navigate(targetId, sessionId, url, from) {
  const deadline = Date.now() + NAVIGATE_WAIT_MS;
  const answer = await Promise.race([send("Page.navigate", { url }, sessionId),
    new Promise((ok) => setTimeout(ok, NAVIGATE_WAIT_MS).unref())]);
  if (!answer || answer.errorText === "net::ERR_ABORTED") return;
  while (Date.now() < deadline) {
    const here = (await send("Target.getTargetInfo", { targetId })).targetInfo.url;
    if (here && here !== from) return;
    await sleep(50);
  }
}

async function openInProfile(profile, url) {
  const marker = `data:,${randomUUID()}`;
  execFileSync(launcher[0], [...launcher.slice(1), "--profile", profile, marker], { stdio: "ignore" });
  for (let i = 0; i < 50; i++) {
    const own = (await pages()).find((t) => t.url === marker);
    if (own) {
      try {
        const { sessionId } = await send("Target.attachToTarget", { targetId: own.targetId, flatten: true });
        await navigate(own.targetId, sessionId, absolute(url), marker);
        return { ...own, sessionId };
      } catch (e) {
        await send("Target.closeTarget", { targetId: own.targetId });
        throw e;
      }
    }
    await sleep(200);
  }
  throw new Error(`${launcher.join(" ")} --profile "${profile}" opened no new tab`);
}
async function probe(profile) {
  const t = await openInProfile(profile, "chrome://version/");
  try {
    for (let i = 0; i < 40; i++) {
      const r = await send("Runtime.evaluate", {
        expression: "document.querySelector('#profile_path')?.textContent || ''", returnByValue: true }, t.sessionId);
      const path = r.result?.value;
      if (path) {
        recordContext(cache, t.browserContextId, path.split("/").pop());
        saveCache();
        return;
      }
      await sleep(100);
    }
  } finally {
    await send("Target.closeTarget", { targetId: t.targetId });
  }
}
async function profileOf(ctx) {
  if (cache[ctx]) return cache[ctx];
  if (process.env.CHROMIUM_PROFILES_NO_PROBE) return "?";
  for (const p of profileDirs()) {
    if (Object.values(cache).includes(p)) continue;
    await probe(p);
    if (cache[ctx]) return cache[ctx];
  }
  return "?";
}

const origin = (u) => { try { const x = new URL(u); return x.protocol.startsWith("http") ? x.origin : x.protocol + "//" + x.host; } catch { return u.slice(0, 40); } };
const [cmd, ...rest] = process.argv.slice(2);

try {
  const list = await pages();
  pruneCache(cache, list.map((t) => t.browserContextId));
  if (cmd === "tabs") {
    const rows = [];
    for (const t of list) rows.push({ targetId: t.targetId, profile: await profileOf(t.browserContextId), title: t.title, origin: origin(t.url) });
    if (rest.includes("--json")) console.log(JSON.stringify(rows, null, 1));
    else for (const r of rows) console.log(`${r.targetId}  ${r.profile.padEnd(10)}  ${r.title.slice(0, 60)}  ${r.origin}`);
  } else if (cmd === "new" && rest.length === 2) {
    const t = await openInProfile(rest[0], rest[1]);
    try { recordContext(cache, t.browserContextId, rest[0]); }
    catch (e) {
      await send("Target.closeTarget", { targetId: t.targetId });
      throw new Error(`tab opened in the wrong profile (${e.message}); closed it`);
    }
    saveCache();
    console.log(t.targetId);
  } else {
    console.error("usage: chromium_profiles.mjs tabs [--json] | new <profile> <url>");
    process.exitCode = 2;
  }
} catch (e) {
  console.error(`chromium_profiles: ${e.message}`);
  process.exitCode = 1;
} finally {
  ws.close();
}
