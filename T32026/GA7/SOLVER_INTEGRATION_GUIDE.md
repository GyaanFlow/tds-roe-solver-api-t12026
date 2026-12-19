# T3-2026 GA7: browser-solver integration guide

How to wire the 11 T3 GA7 questions into the static browser solver (`tds-roe-solver/solvers/T32026/ga7/`) in the same
style as T3 GA1 and GA5 (`api-client.js` URL builders, `/health` wake-up, `window.tdsPatchAnswer`). Exam source:
`exam-tds-2026-09-ga7.js` (snapshot in this folder). Every question is worth 1 mark. Answer-box ids on the exam page are
the **question ids** themselves (`<input id="q-diamond-price-mean">` and so on), so `tdsPatchAnswer(id, value)` works for all.

## 0. Two live origins, and what "HF" means here

| Origin | Status (checked 20 Dec 2026) | Role |
|---|---|---|
| Render `https://tds-roe-solver-api-t12026.onrender.com` | **live**, `/t3ga7/health` 200, CORS `*` | primary. Redeploys from GitHub `main` (`f1f6596`) |
| Hugging Face Space `https://23f1000805-tds-roe-solver-api-t12026.hf.space` | **live**, `/t3ga7/health` 200 and `/t3ga5/health` 200 after the sync `affa9a2` | fallback. CORS echoes the caller's origin, which browsers accept |

Both hosts run the same code and answer identically, so the solver may use either; `pickOrigin()` below races them and uses
the first healthy one. Render and the Space each sleep when idle (about 30-60 s and 20-40 s to wake).

### Keeping the two origins in step (when you change the hub)

1. Commit in a clean clone of `GyaanFlow/tds-roe-solver-api-t12026` and push to GitHub (Render redeploys).
2. Sync the Space repo `https://huggingface.co/spaces/23f1000805/tds-roe-solver-api-t12026` to the same tree and commit it as
   `... (sync <github sha>)`. Push over HTTPS with **Basic** auth (`username:HF_TOKEN`); a Bearer header works for cloning but
   the push is rejected. Read the token from the `HF_TOKEN` environment variable (`.env.example` lists it). Never put it in
   a URL, a file in the repo, `render.yaml` or this solver.
3. The Space rebuilds its Docker image in a few minutes; `GET /t3ga7/health` returning 200 means it is ready. Check both
   origins before telling students it is live.

Hugging Face is also needed **by two questions as the place you deploy to**:

* Q4 asks for two public Spaces (a static one and a Gradio one). The hub generates both file sets.
* Q7 accepts an `hf.space` URL instead of `workers.dev`: the hub generates a FastAPI **Docker Space** version of the fixed
  notes API (`q7hf` files) for people without a Cloudflare account.

The hub itself can never be the submitted URL for Q2/Q3/Q4/Q7 (the grader needs a hostname containing your word on
`workers.dev`, `pages.dev` or `hf.space`), so those four are **file generators**, not live endpoints.

| # | Exam id | Kind | Solver result |
|---|---|---|---|
| Q1 | `q-diamond-price-mean` | computed number | `solved`, paste. You must still unlock "checking" with the browser debugger (the page's own exercise) |
| Q2 | `q-cf-worker-deploy-server` | your Cloudflare Worker | `guide` + files |
| Q3 | `q-cf-pages-deploy-server` | your Pages site | `guide` + file |
| Q4 | `q-hf-spaces-deploy-server` | two of your HF Spaces | `guide` + files |
| Q5 | `q-telegram-bot-server` | your own Telegram bot | `manual` (tag and example name only) |
| Q6 | `q-juice-shop-flags-server` | three flags | `solved`, paste (run Juice Shop yourself to learn the bugs) |
| Q7 | `q-fix-idor-api-server` | your Worker **or** HF Space | `guide` + files (Worker or `q7hf`) |
| Q8 | `q-jwt-triage-server` | eight words | `solved`, paste |
| Q9 | `q-cvss-score-server` | vector, score, rating | `solved`, paste |
| Q10 | `q-git-secret-review-server` | `hash type action` | `solved`, paste |
| Q11 | `q-mcp-tool-review-server` | `tool param sha256` | `solved`, paste |

`{email}` is the trimmed, lower-cased exam email, URL-encoded (`@` becomes `%40`), exactly the form the exam seeds with.

## 1. Shared helper: `ga7/api-client.js`

```js
import { normalizeEmail } from './utils.js';

export const T3GA7_ORIGINS = [
  'https://tds-roe-solver-api-t12026.onrender.com',          // primary
  'https://23f1000805-tds-roe-solver-api-t12026.hf.space',   // Hugging Face mirror
];

export function t3ga7Path(email, suffix = '') {
  const norm = normalizeEmail(email);
  if (!norm || !/^[^\s@/]+@[^\s@/]+\.[^\s@/]+$/.test(norm)) throw new Error('A valid exam email is required.');
  return `/t3ga7/${encodeURIComponent(norm)}${suffix}`;
}

// Both hosts sleep when idle (Render ~30-60 s, Hugging Face ~20-40 s). Race them: the first healthy origin wins.
export async function pickOrigin(onStatus = () => {}, tries = 6) {
  for (let i = 1; i <= tries; i++) {
    onStatus(`Waking the GA7 server (attempt ${i}/${tries})…`);
    const probes = T3GA7_ORIGINS.map(async (origin) => {
      const r = await fetch(`${origin}/t3ga7/health`, { cache: 'no-store', signal: AbortSignal.timeout(15000) });
      if (!r.ok || (await r.json()).status !== 'ok') throw new Error('not ready');
      return origin;
    });
    try { return await Promise.any(probes); } catch { await new Promise(r => setTimeout(r, 4000)); }
  }
  throw new Error('The GA7 server did not wake. Open the health link manually, then retry.');
}

let cachedOrigin = null;
export async function api(email, suffix, { text = false, version = '' } = {}, onStatus) {
  cachedOrigin ??= await pickOrigin(onStatus);
  const url = cachedOrigin + t3ga7Path(email, suffix) + (version ? `?version=${encodeURIComponent(version)}` : '');
  try {
    const r = await fetch(url, { cache: 'no-store', signal: AbortSignal.timeout(20000) });
    if (!r.ok) throw new Error(`GA7 API ${r.status}`);
    return text ? r.text() : r.json();
  } catch (e) {
    cachedOrigin = null;               // origin died mid-session: re-pick next time
    throw e;
  }
}

export const fileUrl = (origin, email, q, name) => origin + t3ga7Path(email, `/files/${q}/${name}`);
```

CORS is `*` on every `/t3ga7` route, so the static page can call it directly. Responses are `Cache-Control: no-store`
and depend only on the email (plus the optional `?version=` the exam might add later).

## 2. Paste questions: Q1, Q6, Q8, Q9, Q10, Q11

One generic module body; each file only sets `id`, `title` and the explanation. The hub returns the finished string at
`GET /t3ga7/{email}/answers/{q}` (JSON with `answer`) or `.../answers/{q}.txt` (bare text).

```js
import { api } from './api-client.js';

export function pasteQuestion({ id, title, q, note }) {
  return {
    id, title,
    async solve(email, ctx = {}) {
      const r = await api(email, `/answers/${q}`, {}, ctx.onStatus);
      window.tdsPatchAnswer?.(id, r.answer);        // fills the exam box; never presses Check or Save
      return { type: 'solved', answer: r.answer, variant: 'Live T3 GA7 API',
        answerDisplay: [`### ${title}`, '```text', r.answer, '```', note(r)].join('\n') };
    },
  };
}
```

```js
// q01-diamond-price.js
import { pasteQuestion } from './paste.js';
export const { id, title, solve } = pasteQuestion({
  id: 'q-diamond-price-mean', title: 'Q1: Average diamond price', q: 'q1',
  note: r => `Your filter: **${r.cut}**, colour **${r.color}** (${r.rows} rows), mean price rounded down.\n\n` +
    'The page says "Checking is locked each time the page loads". Unlock it with the browser debugger (CDP) as the page ' +
    'describes, then press Check. That step is part of the exercise and is yours to do.',
});

// q06-juice-flags.js
export const { id, title, solve } = pasteQuestion({
  id: 'q-juice-shop-flags-server', title: 'Q6: Juice Shop flags', q: 'q6',
  note: r => `Start Juice Shop 20.5.0 with \`NODE_ENV=ctf\` and \`CTF_KEY=${r.key}\` and solve the three challenges to see how ` +
    'each flag appears. A flag is HMAC-SHA1(CTF_KEY, challenge name) in hex, which is what the exam text says. Lab 1 grades ' +
    'your explanation of each bug and its fix separately, so do not skip the learning.',
});

// q08-jwt.js, q09-cvss.js, q10-git-secret.js, q11-mcp-audit.js follow the same pattern with q: 'q8' | 'q9' | 'q10' | 'q11'.
```

Answer shapes (what the exam's own boxes expect):

| Q | Example | Notes |
|---|---|---|
| Q1 | `3470` | whole number; floor of the mean, from the seaborn CSV (53,940 rows, table precomputed) |
| Q6 | `Login Admin: <40 hex>` per line | `Name: flag` lines are accepted |
| Q8 | `bad_signature valid missing_exp …` | eight words in token order, space separated |
| Q9 | `CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:L/A:L 6.6 Medium` | score to one decimal, rounded up per the spec |
| Q10 | `<40-hex commit> api_token revoke` | commit that first added the credential; revoke is the only containment that works on an exposed secret |
| Q11 | `lookup_saffron_shipments employee_id <64 hex>` | tool whose fingerprint changed, its new required parameter, current SHA-256 |

## 3. Deploy questions: the hub generates the files

For these four the solver returns a `guide` result with copy-paste commands. Fetch the values once and render them:

```js
import { api, t3ga7Path, T3GA7_ORIGINS } from './api-client.js';
const curlFile = (origin, email, q, name, out = name) =>
  `curl -fsS "${origin}${t3ga7Path(email, `/files/${q}/${name}`)}" -o ${out}`;
```

### Q2 Cloudflare Worker: `q02-cf-worker.js`

```js
export async function solve(email) {
  const r = await api(email, '/answers/q2');
  const O = T3GA7_ORIGINS[0];
  return { type: 'guide', variant: 'Cloudflare Worker (your account)', answerDisplay: [
    '### Q2: Deploy an API on Cloudflare Workers',
    `Your word **${r.word}**, code **${r.code}**, operation **${r.op}** (rounded down).`,
    '```powershell',
    'mkdir q2; cd q2',
    curlFile(O, email, 'q2', 'worker.js'), curlFile(O, email, 'q2', 'wrangler.jsonc'),
    'npx wrangler login', 'npx wrangler deploy', '```',
    `Submit \`${r.submit}\` (the hostname must contain \`${r.word}\`; use the URL wrangler prints).`,
    'Test: `curl "<url>/?nums=4,9,15,2"` returns `{"code":"…","<op>":<whole number>}` with `Access-Control-Allow-Origin: *`.',
  ].join('\n') };
}
```

### Q3 Cloudflare Pages: `q03-cf-pages.js`

```js
export async function solve(email) {
  const r = await api(email, '/answers/q3');
  return { type: 'guide', variant: 'Cloudflare Pages (your account)', answerDisplay: [
    '### Q3: Publish a page on Cloudflare Pages',
    '```powershell', 'mkdir site',
    curlFile(T3GA7_ORIGINS[0], email, 'q3', 'index.html', 'site/index.html'),
    'npx wrangler login', `npx wrangler pages deploy ./site --project-name ${r.project}`, '```',
    `Submit \`${r.submit}\`. The page must contain exactly one \`<meta name="tds-code" content="${r.code}">\` and no other \`TDSP-\` code.`,
  ].join('\n') };
}
```

### Q4 Hugging Face Spaces (static + Gradio): `q04-hf-spaces.js`

```js
export async function solve(email) {
  const r = await api(email, '/answers/q4');
  const O = T3GA7_ORIGINS[0];
  return { type: 'guide', variant: 'Hugging Face Spaces (your account)', answerDisplay: [
    '### Q4: A static Space and a Gradio Space',
    `Word **${r.word}**, code **${r.code}**, operation **${r.op}**. Both Space names must contain the word.`,
    '```powershell',
    'pip install -U huggingface_hub', 'hf auth login',
    `hf repos create ${r.static_space} --type space --sdk static`,
    curlFile(O, email, 'q4', 'index.html'),
    `hf upload <your-user>/${r.static_space} index.html --repo-type space`,
    `hf repos create ${r.gradio_space} --type space --sdk gradio`,
    curlFile(O, email, 'q4', 'app.py'), curlFile(O, email, 'q4', 'requirements.txt'),
    `hf upload <your-user>/${r.gradio_space} app.py --repo-type space`,
    `hf upload <your-user>/${r.gradio_space} requirements.txt --repo-type space`,
    '```',
    'Open the Gradio Space in a browser just before Check so it is **Running** (free Spaces sleep). ' +
    'Paste the two page links (`https://huggingface.co/spaces/<user>/<name>`), one per line, in any order.',
  ].join('\n') };
}
```

The generated `app.py` exposes `api_name="calc"`, accepts `4,9,15,2` (also with spaces, brackets or `4.0`) and returns
`{"code": "...", "<op>": <whole number>}`. `hf auth login` asks for your token in your own terminal: never type it into
the solver or any page.

### Q7 Fixed notes API: Worker **or** Hugging Face Space: `q07-notes-api.js`

```js
export async function solve(email) {
  const r = await api(email, '/answers/q7');
  const O = T3GA7_ORIGINS[0];
  return { type: 'guide', variant: 'Notes API (your account)', answerDisplay: [
    '### Q7: Fix a leaky notes API',
    `Word **${r.word}**. The hostname you submit must contain it.`,
    '**Option A: Cloudflare Worker**', '```powershell', 'mkdir q7; cd q7',
    curlFile(O, email, 'q7', 'worker.js'), curlFile(O, email, 'q7', 'wrangler.jsonc'),
    'npx wrangler login', 'npx wrangler deploy', '```',
    `Submit \`${r.submit}\`.`, '',
    '**Option B: Hugging Face Docker Space (no Cloudflare account needed)**', '```powershell', 'mkdir q7hf; cd q7hf',
    ...['app.py', 'Dockerfile', 'requirements.txt', 'README.md'].map(f => curlFile(O, email, 'q7hf', f)),
    'hf auth login', `hf repos create ${r.hf_space} --type space --sdk docker`,
    ...['app.py', 'Dockerfile', 'requirements.txt', 'README.md'].map(f => `hf upload <your-user>/${r.hf_space} ${f} --repo-type space`),
    '```',
    `Submit \`https://<your-user>-${r.hf_space}.hf.space\` (the **.hf.space** host, not the huggingface.co page). ` +
    'The Space needs about a minute to build, and a sleeping free Space must be Running when you press Check.',
    '', 'Both versions: Bearer-only auth, ownership check, identical 404 for missing and not-yours, numeric ids only (400 otherwise), ' +
    '`/preview` only for the approved URL and checked before any fetch, redirects disabled.',
  ].join('\n') };
}
```

### Q5 Telegram: `q05-telegram.js` (manual)

```js
export async function solve(email) {
  const r = await api(email, '/answers/q5');
  return { type: 'manual', variant: 'Your own Telegram bot', answerDisplay: [
    '### Q5: Create a Telegram bot',
    `Your tag: **${r.tag}**. Example username: \`${r.example}\`.`,
    '1. In Telegram open @BotFather, send `/newbot`, choose any display name.',
    `2. Choose a username that contains \`${r.tag}\` and ends in \`bot\` (it must start with a letter).`,
    '3. Submit `https://t.me/<username>`. Its page must show a **Start Bot** button.',
    'Keep the bot token private: this question never needs it.',
  ].join('\n') };
}
```

## 4. Module list and registry (`ga7/index.js`)

```js
import * as q1 from './q01-diamond-price.js';   import * as q2 from './q02-cf-worker.js';
import * as q3 from './q03-cf-pages.js';        import * as q4 from './q04-hf-spaces.js';
import * as q5 from './q05-telegram.js';        import * as q6 from './q06-juice-flags.js';
import * as q7 from './q07-notes-api.js';       import * as q8 from './q08-jwt.js';
import * as q9 from './q09-cvss.js';            import * as q10 from './q10-git-secret.js';
import * as q11 from './q11-mcp-audit.js';
export const questions = [q1, q2, q3, q4, q5, q6, q7, q8, q9, q10, q11];   // exam order
```

Add `{ group: 'Weekly Graded Assignments', value: 'ga7', label: 'GA 7 (Security & Deployment)' }` under `T32026` in
`app.js` (the same place GA5 is listed), and call `await pickOrigin(...)` once when the GA7 tab opens so the free servers
are awake before the first answer is needed.

## 5. API reference (all `GET`, CORS `*`, `Cache-Control: no-store`)

| Route | Returns |
|---|---|
| `/t3ga7/health` | `{"status":"ok","service":"t3ga7","questions":[…]}` |
| `/t3ga7/{email}/answers` | all 11 (paste answers in full, deploy questions as values) |
| `/t3ga7/{email}/answers/{q1..q11}` | JSON for one question; add `.txt` for the bare answer text |
| `/t3ga7/{email}/files/{q2,q3,q4,q7,q7hf}/{name}` | raw file: `worker.js`, `wrangler.jsonc`, `index.html`, `app.py`, `requirements.txt`, `Dockerfile`, `README.md` |
| any of the above with `?version=v` | the exam's optional version suffix (empty today) |

Errors: `400 VALID_EMAIL_REQUIRED`, `404 UNKNOWN_QUESTION` / `NO_SUCH_FILE`, `500 INTERNAL_ERROR` (never a traceback).

## 6. Keeping it correct

* `python T32026/GA7/tools/check_exam_drift.py` compares the live exam file with the snapshot (exit 0 identical, 2 changed,
  3 download failed). `--update` swaps the snapshot, rebuilds the node reference and reruns parity.
* `python T32026/GA7/tools/parity_check.py` runs the Python generators against the exam's own code on npm `seedrandom`
  (50 emails, JWT tokens and the MCP fingerprint included). `python -m pytest tests/test_t32026_ga7.py` runs 134 tests,
  including the generated Workers in node and the Space app in FastAPI.
* The solver can also self-check: `GET /t3ga7/{email}/answers/q8` should equal what the exam page shows you for the
  eight tokens; if the exam ever changes its generators, the drift check fails first.

## 7. Safety rules for the solver UI

* Never ask for, store or send a Cloudflare, Hugging Face or Telegram token, a password, or the exam's signed link.
  `wrangler login` and `hf auth login` run in the student's own terminal.
* Never press Check or Save; only fill the boxes (`tdsPatchAnswer`).
* The codes in the generated files identify the student: remind them not to add their email or roll number to the pages.
