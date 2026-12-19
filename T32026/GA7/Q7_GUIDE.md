# Q7 `q-fix-idor-api-server`: Fix a leaky notes API (live API question)

Live on the hub since commit `f1f6596`. The grader calls **your own** deployed API (12 checks), so the hub generates the fixed
code for your email and you deploy it. The submitted hostname must contain your word (shown on the exam page, like
`meadow-2cle`) and end in `workers.dev` or `hf.space`. The hub's own URL cannot be submitted.

`EMAIL` below = your exam email, lower-cased, `@` written as `%40`. `ORIGIN` = `https://tds-roe-solver-api-t12026.onrender.com`
(fallback `https://23f1000805-tds-roe-solver-api-t12026.hf.space`). Free hosts sleep: open `ORIGIN/t3ga7/health` first.

## What the grader checks (from the exam text)

| Request | Required result |
|---|---|
| `GET /notes/<id>` with the owner's token | 200 `{"id","owner","text"}` |
| someone else's token, or a note that does not exist | 404, **same body** for both |
| no `Authorization`, unknown token, or scheme other than `Bearer` | 401, no note content |
| non-numeric id (`/notes/abc`) | 400 or 404, never 5xx |
| `GET /preview?url=...` without a valid Bearer token | 401 |
| `/preview` with `https://example.com/` | 200 `{"status": 200}` |
| `/preview` with any other, missing or malformed url | 400 or 403, **before any fetch** |

The bugs in the starter: missing-note and bad-token crashes (500), no ownership check (IDOR), `split(" ")[1]` accepts any
scheme, `USERS[token]` is looked up without being used, and `/preview` ignores the caller and any `url`. The fixed code
below does all of it and keeps `redirect: "error"` and the fixed preview URL, as the exam asks.

## Option A: Cloudflare Worker (recommended)

```powershell
mkdir q7; cd q7
curl.exe -fsS "ORIGIN/t3ga7/EMAIL/files/q7/worker.js" -o worker.js
curl.exe -fsS "ORIGIN/t3ga7/EMAIL/files/q7/wrangler.jsonc" -o wrangler.jsonc
npx wrangler login      # opens your browser; you sign in, nothing is typed into this tool
npx wrangler deploy     # prints https://<word>-notes.<your-subdomain>.workers.dev
```

Submit the printed URL. Its hostname contains `<word>-notes`, so the name rule is met.

## Option B: Hugging Face Docker Space (no Cloudflare account)

```powershell
mkdir q7hf; cd q7hf
foreach ($f in "app.py","Dockerfile","requirements.txt","README.md") { curl.exe -fsS "ORIGIN/t3ga7/EMAIL/files/q7hf/$f" -o $f }
pip install -U huggingface_hub
hf auth login            # paste your own HF token in your own terminal only
hf repos create <word>-notes --type space --sdk docker
foreach ($f in "app.py","Dockerfile","requirements.txt","README.md") { hf upload <your-user>/<word>-notes $f --repo-type space }
```

Wait about a minute for the build (Space page shows **Running**). Submit
`https://<your-user>-<word>-notes.hf.space` (the `.hf.space` host, not the `huggingface.co/spaces/...` page). Free Spaces
sleep when idle, so open that URL in a browser just before pressing Check.

## Test before you press Check

Tokens and note ids are on the exam page ("Your values"). Replace `URL`, `TOK_A`, `TOK_B`, `ID_A` (A's note) and `ID_B`.

```powershell
curl.exe -i "URL/notes/ID_A" -H "Authorization: Bearer TOK_A"      # 200, owner, text
curl.exe -i "URL/notes/ID_B" -H "Authorization: Bearer TOK_A"      # 404
curl.exe -i "URL/notes/999999" -H "Authorization: Bearer TOK_A"    # 404, identical body to the line above
curl.exe -i "URL/notes/ID_A"                                       # 401
curl.exe -i "URL/notes/ID_A" -H "Authorization: Basic TOK_A"       # 401
curl.exe -i "URL/notes/abc" -H "Authorization: Bearer TOK_A"       # 400
curl.exe -i "URL/preview?url=https://example.com/"                 # 401
curl.exe -i "URL/preview?url=https://example.com/" -H "Authorization: Bearer TOK_A"   # 200 {"status":200}
curl.exe -i "URL/preview?url=http://169.254.169.254/" -H "Authorization: Bearer TOK_A" # 400, no fetch
```

Check reports all failing checks together, so any line that differs from the comment tells you which rule to look at.

## Common problems

* **404 on everything / wrong host:** you submitted the `huggingface.co/spaces/...` page; use the `.hf.space` host.
* **Worker name has no word:** the file sets `name` to `<word>-notes`; do not rename it in `wrangler.jsonc`.
* **First Check times out:** the free Space or Render server was asleep. Open the URL (or `/t3ga7/health`) and retry.
* **`/preview` returns 502:** `example.com` was unreachable from your host at that moment; retry. Redirects stay disabled on purpose.
* Keep your tokens and the `NOTE-` code out of public repos longer than needed; they identify you.

## Self-check inside the hub

`python -m pytest tests/test_t32026_ga7.py -k "q7"` runs the generated Worker in node and the Space app in FastAPI against
every row of the table above, including `__proto__`/`constructor` tokens, a repeated `url=` parameter and a redirect failure.
