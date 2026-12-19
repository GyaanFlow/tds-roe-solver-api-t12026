# T3-2026 GA7 helper hub

Mounted at `/t3ga7` by `hf_space/app.py`. Exam source: `exam-tds-2026-09-ga7.js` (11 questions, 1 mark each).
Every per-student value is regenerated from the exam's own seeded generators (`generators.py`, verified bit-for-bit
against the exam code on npm `seedrandom`: `python tools/parity_check.py`, 50 emails, 0 mismatches, JWT tokens included).

| # | Exam id | What the hub gives | Who deploys |
|---|---|---|---|
| Q1 | `q-diamond-price-mean` | the answer (floor of the mean price for your cut and colour; table precomputed from the seaborn CSV, 53,940 rows) | paste. The page's "checking is locked" gate is a browser-debugger exercise you do yourself |
| Q2 | `q-cf-worker-deploy-server` | `worker.js` + `wrangler.jsonc` with your code and operation | you, on your Cloudflare account |
| Q3 | `q-cf-pages-deploy-server` | `index.html` with your `tds-code` meta tag | you (Pages or Workers static assets) |
| Q4 | `q-hf-spaces-deploy-server` | static `index.html`, Gradio `app.py` (api_name `calc`), `requirements.txt` | you, on your Hugging Face account |
| Q5 | `q-telegram-bot-server` | your tag and an example username | you, in Telegram with @BotFather (never share the token) |
| Q6 | `q-juice-shop-flags-server` | CTF key, the three challenges, and flags = HMAC-SHA1(key, challenge name) as the exam text states | run Juice Shop yourself to learn the bugs (Lab 1 grades the explanation separately) |
| Q7 | `q-fix-idor-api-server` | fixed `worker.js` (Bearer-only auth, ownership check, identical 404, numeric id, SSRF guard, no redirects) + `wrangler.jsonc` | you, on Cloudflare, **or** as a FastAPI Docker Space on Hugging Face (`q7hf`: `app.py`, `Dockerfile`, `requirements.txt`, `README.md`; the exam accepts an `hf.space` URL) |
| Q8 | `q-jwt-triage-server` | eight reasons in order (tokens re-verified independently in the tests) | paste |
| Q9 | `q-cvss-score-server` | vector, score, rating | paste |
| Q10 | `q-git-secret-review-server` | `<hash> <type> revoke` | paste |
| Q11 | `q-mcp-tool-review-server` | `<tool> <new required param> <sha256>` | paste |

The hub itself can never be the submitted URL for Q2/Q3/Q4/Q7: the grader requires a hostname containing your word on
`workers.dev`, `pages.dev` or `hf.space`.

## Routes (origin = the Render host; `{email}` is the lower-cased exam email, `@` as `%40`)

* `GET /t3ga7/health`
* `GET /t3ga7/{email}/answers`: every question (pasteable answers in full, deploy questions as values)
* `GET /t3ga7/{email}/answers/{q1..q11}` (add `.txt` for the bare answer text)
* `GET /t3ga7/{email}/files/{q2|q3|q4|q7|q7hf}/{worker.js|wrangler.jsonc|index.html|app.py|requirements.txt}`: raw files for `curl -o`

Tests: `python -m pytest tests/test_t32026_ga7.py` (134 tests; runs the generated Workers in node with a mocked `fetch`).

Browser-solver wiring (static site, Render + Hugging Face origins): [SOLVER_INTEGRATION_GUIDE.md](SOLVER_INTEGRATION_GUIDE.md).
