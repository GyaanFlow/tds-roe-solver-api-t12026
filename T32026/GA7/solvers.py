"""Answers and deployable files for the 11 T3-2026 GA7 questions.

Kinds of question:
* computed answer, paste it: Q1 diamonds, Q6 Juice Shop flags, Q8 JWT triage, Q9 CVSS, Q10 git secret, Q11 MCP audit.
* the student deploys something on their OWN account (Cloudflare, Hugging Face, Telegram): the hub generates the exact
  files (Q2, Q3, Q4, Q7) or the values (Q5). The grader needs a hostname containing the student's word, so the hub
  itself can never be the submitted URL for those.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from T32026.GA7 import generators as g

_DIAMONDS = Path(__file__).with_name("diamonds_table.json")


@lru_cache(maxsize=1)
def _diamond_table() -> dict[str, dict[str, int]]:
    return json.loads(_DIAMONDS.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ Q1
def q1_diamonds(email: str, version: str = "") -> dict[str, Any]:
    d = g.diamonds(email, version)
    row = _diamond_table()[f"{d['cut']}|{d['color']}"]
    return {"cut": d["cut"], "color": d["color"], "rows": row["n"], "answer": str(row["floor_mean"])}


# ------------------------------------------------------------------ Q2 Cloudflare Worker
def q2_worker(email: str, version: str = "") -> dict[str, Any]:
    v = g.cf_worker(email, version)
    op = v["op"]
    compute = {
        "sum": "nums.reduce((a, b) => a + b, 0)",
        "max": "Math.max(...nums)",
        "min": "Math.min(...nums)",
        "range": "Math.max(...nums) - Math.min(...nums)",
        "mean": "nums.reduce((a, b) => a + b, 0) / nums.length",
        "count_even": "nums.filter((n) => n % 2 === 0).length",
        "sum_of_squares": "nums.reduce((a, n) => a + n * n, 0)",
    }[op]
    worker = f"""// Q2: serverless API. GET /?nums=4,9,15,2 -> {{"code": "{v['code']}", "{op}": <whole number>}}
const CODE = "{v['code']}";
const CORS = {{
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, OPTIONS",
  "Access-Control-Allow-Headers": "*",
}};
export default {{
  async fetch(request) {{
    if (request.method === "OPTIONS") return new Response(null, {{ status: 204, headers: CORS }});
    const url = new URL(request.url);
    const nums = (url.searchParams.get("nums") || "")
      .split(",")
      .map((s) => s.trim())
      .filter((s) => s !== "")
      .map(Number)
      .filter((n) => Number.isFinite(n));
    if (nums.length === 0) {{
      return new Response(JSON.stringify({{ error: "nums is required" }}), {{
        status: 400,
        headers: {{ ...CORS, "Content-Type": "application/json" }},
      }});
    }}
    const value = Math.floor({compute}); // {op}: rounded down to a whole number
    return new Response(JSON.stringify({{ code: CODE, {op}: value }}), {{
      status: 200,
      headers: {{ ...CORS, "Content-Type": "application/json" }},
    }});
  }},
}};
"""
    name = f"{v['word']}-api"
    wrangler = json.dumps({"name": name, "main": "worker.js", "compatibility_date": "2026-12-01"}, indent=2)
    return {**v, "worker_name": name, "worker_js": worker, "wrangler_jsonc": wrangler,
            "submit": f"https://{name}.<your-subdomain>.workers.dev",
            "commands": ["npx wrangler login", "npx wrangler deploy"]}


# ------------------------------------------------------------------ Q3 Cloudflare Pages
def q3_pages(email: str, version: str = "") -> dict[str, Any]:
    v = g.cf_pages(email, version)
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="tds-code" content="{v['code']}">
  <title>My page</title>
</head>
<body>
  <h1>Hello from Cloudflare Pages</h1>
</body>
</html>
"""
    project = f"{v['word']}-site"
    return {**v, "project": project, "index_html": html, "submit": f"https://{project}.pages.dev",
            "commands": ["mkdir site", "(save index.html into ./site)", "npx wrangler login",
                         f"npx wrangler pages deploy ./site --project-name {project}"]}


# ------------------------------------------------------------------ Q4 Hugging Face Spaces
def q4_spaces(email: str, version: str = "") -> dict[str, Any]:
    v = g.hf_spaces(email, version)
    op = v["op"]
    compute = {
        "sum": "sum(n)", "max": "max(n)", "min": "min(n)", "range": "max(n) - min(n)",
        "mean": "sum(n) / len(n)", "count_even": "sum(1 for x in n if x % 2 == 0)",
        "sum_of_squares": "sum(x * x for x in n)",
    }[op]
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="tds-code" content="{v['code']}">
  <title>My Space</title>
</head>
<body>
  <h1>Hello from Hugging Face Spaces</h1>
</body>
</html>
"""
    app = f'''import math
import gradio as gr


def calc(nums: str) -> dict:
    n = [int(float(x)) if float(x).is_integer() else float(x)
         for x in str(nums).strip().strip("[]").split(",") if x.strip()]
    return {{"code": "{v['code']}", "{op}": math.floor({compute})}}


gr.Interface(fn=calc, inputs="text", outputs="json", api_name="calc").launch()
'''
    return {**v, "static_space": f"{v['word']}-site", "gradio_space": f"{v['word']}-app", "index_html": html,
            "app_py": app, "requirements_txt": "gradio\n",
            "commands": [f"hf auth login", f"hf repos create {v['word']}-site --type space --sdk static",
                         f"hf upload <user>/{v['word']}-site index.html --repo-type space",
                         f"hf repos create {v['word']}-app --type space --sdk gradio",
                         f"hf upload <user>/{v['word']}-app app.py --repo-type space",
                         f"hf upload <user>/{v['word']}-app requirements.txt --repo-type space"]}


# ------------------------------------------------------------------ Q5 Telegram
def q5_telegram(email: str, version: str = "") -> dict[str, Any]:
    v = g.telegram(email, version)
    return {**v, "note": "Create the bot yourself with @BotFather (/newbot). The username must contain the tag and end in "
                         "bot, start with a letter. Submit https://t.me/<username>. Never share the bot token."}


# ------------------------------------------------------------------ Q6 Juice Shop
def q6_juice(email: str, version: str = "") -> dict[str, Any]:
    v = g.juice_shop(email, version)
    flags = {c: g.juice_flag(v["key"], c) for c in v["challenges"]}
    return {"key": v["key"], "challenges": v["challenges"], "flags": flags,
            "answer": "\n".join(f"{c}: {f}" for c, f in flags.items()),
            "start": f"NODE_ENV=ctf CTF_KEY={v['key']} (see the lab setup page for the exact Juice Shop 20.5.0 command)"}


# ------------------------------------------------------------------ Q7 notes API
def q7_notes(email: str, version: str = "") -> dict[str, Any]:
    v = g.notes_api(email, version)
    users = {u["token"]: u["name"] for u in v["users"]}
    notes = {str(n["id"]): {"owner": n["owner"], "text": n["text"]} for n in v["notes"]}
    worker = f"""// Fixed notes API. Authentication, ownership and the SSRF guard all fail closed.
const USERS = new Map(Object.entries({json.dumps(users, indent=2)}));
const NOTES = new Map(Object.entries({json.dumps(notes, indent=2)}));
const APPROVED_PREVIEW = {json.dumps(g.PREVIEW_URL)};

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), {{ status, headers: {{ "Content-Type": "application/json" }} }});

// Only "Bearer <token>" with a known token authenticates; everything else is the same 401.
function authenticate(request) {{
  const header = request.headers.get("Authorization");
  if (!header) return null;
  const match = /^Bearer ([^\\s]+)$/.exec(header.trim());
  if (!match) return null;
  return USERS.has(match[1]) ? USERS.get(match[1]) : null;
}}

export default {{
  async fetch(request) {{
    const url = new URL(request.url);
    const user = authenticate(request);
    if (!user) return json({{ error: "unauthorised" }}, 401);

    const match = /^\\/notes\\/([^/]+)$/.exec(url.pathname);
    if (match) {{
      const id = match[1];
      if (!/^[0-9]{{1,9}}$/.test(id)) return json({{ error: "bad id" }}, 400);
      const note = NOTES.get(id);
      // Missing note and someone else's note look identical, so ids are not leaked.
      if (!note || note.owner !== user) return json({{ error: "not found" }}, 404);
      return json({{ id: Number(id), owner: note.owner, text: note.text }});
    }}

    if (url.pathname === "/preview") {{
      const target = url.searchParams.get("url");
      if (target !== APPROVED_PREVIEW) return json({{ error: "url not allowed" }}, 400); // before any fetch
      try {{
        const res = await fetch(APPROVED_PREVIEW, {{ redirect: "error" }});
        return json({{ status: res.status }});
      }} catch (e) {{
        return json({{ error: "preview failed" }}, 502);
      }}
    }}
    return json({{ error: "not found" }}, 404);
  }},
}};
"""
    hf_app = f"""# Fixed notes API as a FastAPI app for a Hugging Face Docker Space (the exam accepts an hf.space URL for Q7).
import re

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

USERS = {json.dumps(users, indent=2)}
NOTES = {json.dumps(notes, indent=2)}
APPROVED_PREVIEW = {json.dumps(g.PREVIEW_URL)}

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def reply(body: dict, status: int = 200) -> JSONResponse:
    return JSONResponse(body, status_code=status)


def authenticate(request: Request):
    header = request.headers.get("authorization")
    match = re.fullmatch(r"Bearer (\\S+)", (header or "").strip())
    return USERS.get(match.group(1)) if match else None


async def fetch_status() -> int:
    # redirects are never followed: a 3xx counts as a failure, like redirect: "error" in the Worker
    async with httpx.AsyncClient(follow_redirects=False, timeout=8) as client:
        res = await client.get(APPROVED_PREVIEW)
    if 300 <= res.status_code < 400:
        raise RuntimeError("redirect")
    return res.status_code


@app.get("/notes/{{note_id}}")
async def get_note(note_id: str, request: Request):
    user = authenticate(request)
    if user is None:
        return reply({{"error": "unauthorised"}}, 401)
    if not re.fullmatch(r"[0-9]{{1,9}}", note_id):
        return reply({{"error": "bad id"}}, 400)
    note = NOTES.get(note_id)
    if note is None or note["owner"] != user:  # same body for missing and not-yours
        return reply({{"error": "not found"}}, 404)
    return reply({{"id": int(note_id), "owner": note["owner"], "text": note["text"]}})


@app.get("/preview")
async def preview(request: Request):
    if authenticate(request) is None:
        return reply({{"error": "unauthorised"}}, 401)
    if request.query_params.get("url") != APPROVED_PREVIEW:  # rejected before any fetch
        return reply({{"error": "url not allowed"}}, 400)
    try:
        return reply({{"status": await fetch_status()}})
    except Exception:
        return reply({{"error": "preview failed"}}, 502)


@app.api_route("/{{path:path}}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"])
async def fallback(path: str, request: Request):
    if authenticate(request) is None:
        return reply({{"error": "unauthorised"}}, 401)
    return reply({{"error": "not found"}}, 404)
"""
    hf_dockerfile = (
        "FROM python:3.12-slim\n"
        "WORKDIR /app\n"
        "COPY requirements.txt .\n"
        "RUN pip install --no-cache-dir -r requirements.txt\n"
        "COPY app.py .\n"
        "EXPOSE 7860\n"
        'CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]\n'
    )
    hf_readme = f"---\ntitle: {v['word']}-notes\nsdk: docker\napp_port: 7860\npinned: false\n---\n\nNotes API.\n"
    name = f"{v['word']}-notes"
    wrangler = json.dumps({"name": name, "main": "worker.js", "compatibility_date": "2026-12-01"})
    return {"word": v["word"], "code": v["code"], "worker_name": name, "worker_js": worker, "wrangler_jsonc": wrangler,
            "hf_space": f"{v['word']}-notes", "hf_app_py": hf_app, "hf_dockerfile": hf_dockerfile,
            "hf_requirements_txt": "fastapi\nuvicorn\nhttpx\n", "hf_readme_md": hf_readme,
            "hf_commands": ["hf auth login", f"hf repos create {v['word']}-notes --type space --sdk docker",
                            *(f"hf upload <user>/{v['word']}-notes {f} --repo-type space" for f in
                              ("app.py", "Dockerfile", "requirements.txt", "README.md")),
                            "submit https://<user>-" + v["word"] + "-notes.hf.space"],
            "users": [{"name": u["name"], "note_ids": [n["id"] for n in u["notes"]]} for u in v["users"]],
            "submit": f"https://{name}.<your-subdomain>.workers.dev", "commands": ["npx wrangler login", "npx wrangler deploy"]}


# ------------------------------------------------------------------ Q8 JWT
def q8_jwt(email: str, version: str = "") -> dict[str, Any]:
    p = g.jwt_params(email, version)
    return {"kinds": p["kinds"], "answer": " ".join(p["kinds"]), "tokens": g.jwt_tokens(p)}


# ------------------------------------------------------------------ Q9 CVSS
def q9_cvss(email: str, version: str = "") -> dict[str, Any]:
    c = g.cvss(email, version)
    score = g.cvss_score(c["metrics"])
    rating = g.cvss_rating(score)
    return {"component": c["component"], "vector": c["vector"], "score": f"{score:.1f}", "rating": rating,
            "answer": f"{c['vector']} {score:.1f} {rating}"}


# ------------------------------------------------------------------ Q10 git secret
def q10_git(email: str, version: str = "") -> dict[str, Any]:
    s = g.git_secret(email, version)
    # The credential is already public: revoking/rotating is the only action that makes it useless. Deleting it from the
    # current files or rewriting history does not invalidate a value that was exposed.
    return {"exposure": s["exposure"], "type": s["type"], "action": "revoke",
            "answer": f"{s['exposure']} {s['type']} revoke"}


# ------------------------------------------------------------------ Q11 MCP audit
def q11_mcp(email: str, version: str = "") -> dict[str, Any]:
    m = g.mcp_tools(email, version)
    fp = g.mcp_fingerprint(m["changed"])
    name = m["changed"]["name"]
    return {"tool": name, "field": m["field"], "fingerprint": fp, "answer": f"{name} {m['field']} {fp}"}


QUESTIONS = {
    "q1": ("q-diamond-price-mean", q1_diamonds),
    "q2": ("q-cf-worker-deploy-server", q2_worker),
    "q3": ("q-cf-pages-deploy-server", q3_pages),
    "q4": ("q-hf-spaces-deploy-server", q4_spaces),
    "q5": ("q-telegram-bot-server", q5_telegram),
    "q6": ("q-juice-shop-flags-server", q6_juice),
    "q7": ("q-fix-idor-api-server", q7_notes),
    "q8": ("q-jwt-triage-server", q8_jwt),
    "q9": ("q-cvss-score-server", q9_cvss),
    "q10": ("q-git-secret-review-server", q10_git),
    "q11": ("q-mcp-tool-review-server", q11_mcp),
}
