import fs from 'node:fs';
import { domainFilter } from './chromium_cookie_domains.mjs';
const [srcPort, dstPort, tid, domains] = process.argv.slice(2);
const wanted = domainFilter(domains);
function rpc(url) {
  const ws = new WebSocket(url); let id = 0; const pend = new Map();
  const ready = new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (pend.has(d.id)) { const p = pend.get(d.id); pend.delete(d.id); d.error ? p.j(new Error(JSON.stringify(d.error))) : p.r(d.result); } };
  return { ready, close: () => ws.close(), call: (method, params = {}) => new Promise((r, j) => { const i = ++id; pend.set(i, { r, j }); ws.send(JSON.stringify({ id: i, method, params })); }) };
}
const v = await (await fetch(`http://127.0.0.1:${srcPort}/json/version`)).json();
const src = rpc(v.webSocketDebuggerUrl); await src.ready;
const { cookies } = await src.call('Storage.getCookies');
src.close();
const g = cookies.filter(c => wanted.test(c.domain));
console.log('source cookies', cookies.length, 'matching', g.length, 'domains', [...new Set(g.map(c => c.domain))].join(' '));
const dst = rpc(`ws://127.0.0.1:${dstPort}/devtools/page/${tid}`); await dst.ready;
const params = g.map(c => { const p = { name: c.name, value: c.value, domain: c.domain, path: c.path, secure: c.secure, httpOnly: c.httpOnly, sameSite: c.sameSite, priority: c.priority, sourceScheme: c.sourceScheme, sourcePort: c.sourcePort }; if (!c.session) p.expires = c.expires; if (c.partitionKey) p.partitionKey = c.partitionKey; Object.keys(p).forEach(k => p[k] === undefined && delete p[k]); if (c.name.startsWith('__Host-')) delete p.domain, p.url = 'https://' + c.domain.replace(/^\./, '') + '/'; return p; });
await dst.call('Network.enable');
let ok = 0;
for (const p of params) { try { await dst.call('Network.setCookie', p); ok++; } catch (e) { console.log('fail', p.name, p.domain, e.message.slice(0, 120)); } }
console.log('set', ok, 'of', params.length);
dst.close();
