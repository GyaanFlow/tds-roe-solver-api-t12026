// Usage: node ga7_worker_harness.mjs <worker.mjs> '<json array of {url, headers?}>'
// Runs a Cloudflare-style module Worker with a mocked global fetch; prints [{status, body, outbound}] per request.
import { pathToFileURL } from "node:url";
const worker = (await import(pathToFileURL(process.argv[2]).href)).default;
const reqs = JSON.parse(process.argv[3]);
const out = [];
for (const r of reqs) {
  const outbound = [];
  globalThis.fetch = async (url, init) => { outbound.push({ url: String(url), redirect: init && init.redirect }); return new Response("ok", { status: 200 }); };
  const res = await worker.fetch(new Request(r.url, { method: r.method || "GET", headers: r.headers || {} }));
  let body = await res.text();
  out.push({ status: res.status, body, outbound, cors: res.headers.get("access-control-allow-origin") });
}
console.log(JSON.stringify(out));
