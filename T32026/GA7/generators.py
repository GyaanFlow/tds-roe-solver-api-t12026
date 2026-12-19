"""Per-student generators for T3-2026 GA7, ported from ``exam-tds-2026-09-ga7.js``.

Every question seeds ``seedrandom`` (npm default ARC4) with ``"{questionId}#{email.strip().lower()}#{version}"`` and
then draws in a fixed order. The draw order below mirrors the exam source line by line; ``tests/test_t32026_ga7.py``
compares every value with the exam's own functions running on npm ``seedrandom`` (``tools/ref_generators.js``).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import math
from typing import Any, Callable

from T22026.shared.seedrandom_arc4 import SeedRandom

WORDS = [
    "amber", "anvil", "aspen", "atlas", "basil", "birch", "bison", "cedar", "comet", "coral", "crane", "delta", "ember",
    "falcon", "fjord", "flint", "gecko", "glade", "harbor", "hazel", "heron", "indigo", "iris", "jade", "kestrel",
    "lagoon", "lotus", "lynx", "maple", "meadow", "nebula", "nova", "oasis", "onyx", "orbit", "otter", "pebble", "pixel",
    "quartz", "raven", "ridge", "saffron", "sequoia", "sierra", "summit", "tundra", "umber", "velvet", "willow", "zephyr",
]
HEX = "0123456789abcdef"
ALNUM = "abcdefghijklmnopqrstuvwxyz0123456789"
HEX_UPPER = "0123456789ABCDEF"

Rng = Callable[[], float]


def norm_email(email: str) -> str:
    return str(email or "").strip().lower()


def rng_for(question_id: str, email: str, version: str = "") -> Rng:
    return SeedRandom(f"{question_id}#{norm_email(email)}#{version}")


def pick(r: Rng, items: list) -> Any:
    return items[int(math.floor(r() * len(items)))]


def pick_str(r: Rng, alphabet: str, n: int) -> str:
    return "".join(pick(r, list(alphabet)) for _ in range(n))


def shuffle(r: Rng, items: list) -> list:
    out = list(items)
    for i in range(len(out) - 1, 0, -1):
        j = int(math.floor(r() * (i + 1)))
        out[i], out[j] = out[j], out[i]
    return out


def weighted(r: Rng, weights: dict[str, int]) -> str:
    entries = list(weights.items())
    o = r() * sum(w for _, w in entries)
    for key, w in entries:
        o -= w
        if o < 0:
            return key
    return entries[-1][0]


# ------------------------------------------------------------------ shared operation table (Q2, Q4)
OPS: dict[str, tuple[str, Callable[[list[int]], float]]] = {
    "sum": ("the sum of the numbers", lambda n: sum(n)),
    "max": ("the largest number", lambda n: max(n)),
    "min": ("the smallest number", lambda n: min(n)),
    "range": ("the largest number minus the smallest number", lambda n: max(n) - min(n)),
    "mean": ("the arithmetic mean", lambda n: sum(n) / len(n)),
    "count_even": ("how many of the numbers are even", lambda n: sum(1 for x in n if x % 2 == 0)),
    "sum_of_squares": ("the sum of the squares of the numbers", lambda n: sum(x * x for x in n)),
}


def op_value(op: str, nums: list[int]) -> int:
    """Floor of the operation, exactly ``Math.floor(D[op].compute(nums))``."""
    return int(math.floor(OPS[op][1](nums)))


# ------------------------------------------------------------------ Q1 diamonds
CUTS = ["Fair", "Good", "Very Good", "Premium", "Ideal"]
COLORS = ["D", "E", "F", "G", "H", "I", "J"]


def diamonds(email: str, version: str = "") -> dict[str, str]:
    r = rng_for("q-diamond-price-mean", email, version)
    cut = CUTS[int(math.floor(r() * len(CUTS)))]
    color = COLORS[int(math.floor(r() * len(COLORS)))]
    return {"cut": cut, "color": color}


# ------------------------------------------------------------------ Q2 Cloudflare Worker
def cf_worker(email: str, version: str = "") -> dict[str, str]:
    r = rng_for("q-cf-worker-deploy-server", email, version)
    word = f"{pick(r, WORDS)}-{pick_str(r, ALNUM, 4)}"
    code = f"TDS-{pick_str(r, HEX_UPPER, 6)}"
    op = pick(r, list(OPS.keys()))
    return {"word": word, "code": code, "op": op}


# ------------------------------------------------------------------ Q3 Cloudflare Pages
def cf_pages(email: str, version: str = "") -> dict[str, str]:
    r = rng_for("q-cf-pages-deploy-server", email, version)
    word = f"{pick(r, WORDS)}-{pick_str(r, ALNUM, 4)}"
    code = f"TDSP-{pick_str(r, HEX_UPPER, 6)}"
    return {"word": word, "code": code}


# ------------------------------------------------------------------ Q4 Hugging Face Spaces
def hf_spaces(email: str, version: str = "") -> dict[str, str]:
    r = rng_for("q-hf-spaces-deploy-server", email, version)
    word = f"{pick(r, WORDS)}-{pick_str(r, ALNUM, 4)}"
    code = f"TDSH-{pick_str(r, HEX_UPPER, 6)}"
    op = pick(r, list(OPS.keys()))
    return {"word": word, "code": code, "op": op}


# ------------------------------------------------------------------ Q5 Telegram
def telegram(email: str, version: str = "") -> dict[str, str]:
    r = rng_for("q-telegram-bot-server", email, version)
    num = str(int(math.floor(r() * 1e4))).zfill(4)
    tail = "".join(ALNUM[int(math.floor(r() * len(ALNUM)))] for _ in range(6))
    tag = f"{num}_{tail}"
    return {"tag": tag, "example": f"tds_{tag}_bot"}


# ------------------------------------------------------------------ Q6 Juice Shop
JUICE_GROUPS = [
    ["Confidential Document", "Exposed Metrics", "Error Handling"],
    ["Login Admin", "Password Strength", "View Basket"],
    ["Forged Feedback", "Database Schema", "User Credentials"],
]


def juice_shop(email: str, version: str = "") -> dict[str, Any]:
    r = rng_for("q-juice-shop-flags-server", email, version)
    key = f"tds-{pick_str(r, HEX, 24)}"
    challenges = [shuffle(r, group)[0] for group in JUICE_GROUPS]
    return {"key": key, "challenges": challenges}


def juice_flag(key: str, challenge: str) -> str:
    """OWASP Juice Shop (``lib/utils.ts`` ctfFlag): HMAC-SHA1 keyed with ``CTF_KEY`` over the challenge name, hex."""
    return hmac.new(key.encode(), challenge.encode(), hashlib.sha1).hexdigest()


# ------------------------------------------------------------------ Q7 notes API
NOTE_USERS = ["asha", "ravi", "meera", "kiran", "tara", "nikhil", "isha", "dev", "anika", "omar"]
PREVIEW_URL = "https://example.com/"


def notes_api(email: str, version: str = "") -> dict[str, Any]:
    r = rng_for("q-fix-idor-api-server", email, version)
    word = f"{pick(r, WORDS)}-{pick_str(r, ALNUM, 4)}"
    code = f"NOTE-{pick_str(r, HEX, 6).upper()}"
    first, second = shuffle(r, NOTE_USERS)[:2]
    ids: list[int] = []
    while len(ids) < 6:  # a Set in the exam: repeated draws are dropped but still consume the stream
        n = 100 + int(math.floor(r() * 900))
        if n not in ids:
            ids.append(n)
    users = []
    for index, name in enumerate([first, second]):
        token = f"tok_{pick_str(r, HEX, 20)}"
        notes = [{"id": nid, "owner": name, "text": f"{code} {name} note {m + 1}"}
                 for m, nid in enumerate(ids[index * 3:index * 3 + 3])]
        users.append({"name": name, "token": token, "notes": notes})
    return {"word": word, "code": code, "users": users, "notes": [n for u in users for n in u["notes"]]}


# ------------------------------------------------------------------ Q8 JWT triage
JWT_KINDS = ["valid", "expired", "not_yet_valid", "wrong_audience", "wrong_issuer", "bad_signature", "alg_none",
             "missing_exp"]
JWT_NOW = 1797328800  # Date.UTC(2026, 11, 15, 10, 0, 0) / 1000
JWT_COUNT = 8


def jwt_params(email: str, version: str = "") -> dict[str, Any]:
    r = rng_for("q-jwt-triage-server", email, version)
    o = pick(r, WORDS)
    u = pick(r, [w for w in WORDS if w != o])
    kinds = list(JWT_KINDS)
    for _ in range(2):
        idx = int(math.floor(r() * JWT_COUNT))  # JS evaluates the index expression before the right-hand side
        kinds[idx] = pick(r, JWT_KINDS)
    if "valid" not in kinds:
        kinds[int(math.floor(r() * JWT_COUNT))] = "valid"
    # The exam builds its result object literal in this order: secret, ..., otherSecret, kinds, subjects, offsets, flip.
    secret = f"{o}-{pick_str(r, ALNUM, 30)}"
    other_secret = f"{u}-{pick_str(r, ALNUM, 30)}"
    kinds = shuffle(r, kinds)
    subjects = [f"user-{pick_str(r, ALNUM, 5)}" for _ in range(JWT_COUNT)]
    offsets = [60 + int(math.floor(r() * 3000)) for _ in range(JWT_COUNT)]
    flip = [r() < 0.5 for _ in range(JWT_COUNT)]
    return {
        "secret": secret, "aud": f"api.{o}.example", "iss": f"https://login.{o}.example",
        "otherAud": f"api.{u}.example", "otherIss": f"https://login.{u}.example", "otherSecret": other_secret,
        "kinds": kinds, "subjects": subjects, "offsets": offsets, "flip": flip,
    }


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _enc(obj: Any) -> str:
    return _b64(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode())


def _sign(secret: str, signing_input: str) -> str:
    return _b64(hmac.new(secret.encode(), signing_input.encode(), hashlib.sha256).digest())


def jwt_tokens(p: dict[str, Any]) -> list[str]:
    tokens = []
    for i, kind in enumerate(p["kinds"]):
        off = p["offsets"][i]
        payload: dict[str, Any] = {"iss": p["iss"], "sub": p["subjects"][i], "aud": p["aud"],
                                   "iat": JWT_NOW - 600 - off, "exp": JWT_NOW + 3600 + off}
        header = {"alg": "HS256", "typ": "JWT"}
        if kind == "expired":
            payload["exp"] = JWT_NOW - off
        if kind == "not_yet_valid":
            payload["nbf"] = JWT_NOW + 600 + off
        if kind == "wrong_audience":
            payload["aud"] = p["otherAud"]
        if kind == "wrong_issuer":
            payload["iss"] = p["otherIss"]
        if kind == "missing_exp":
            del payload["exp"]
        if kind == "alg_none":
            tokens.append(f"{_enc({'alg': 'none', 'typ': 'JWT'})}.{_enc(payload)}.")
            continue
        if kind == "bad_signature":
            if p["flip"][i]:
                tokens.append(f"{_enc(header)}.{_enc(payload)}.{_sign(p['otherSecret'], f'{_enc(header)}.{_enc(payload)}')}")
            else:
                signing = f"{_enc(header)}.{_enc(payload)}"
                sig = _sign(p["secret"], signing)
                tampered = {**payload, "sub": f"{p['subjects'][i]}-admin", "role": "admin"}
                tokens.append(f"{_enc(header)}.{_enc(tampered)}.{sig}")
            continue
        signing = f"{_enc(header)}.{_enc(payload)}"
        tokens.append(f"{signing}.{_sign(p['secret'], signing)}")
    return tokens


# ------------------------------------------------------------------ Q9 CVSS 3.1
CVSS_ORDER = ["AV", "AC", "PR", "UI", "S", "C", "I", "A"]


def cvss(email: str, version: str = "") -> dict[str, Any]:
    r = rng_for("q-cvss-score-server", email, version)
    while True:
        m = {
            "AV": weighted(r, {"N": 50, "A": 15, "L": 25, "P": 10}),
            "AC": weighted(r, {"L": 70, "H": 30}),
            "PR": weighted(r, {"N": 45, "L": 40, "H": 15}),
            "UI": weighted(r, {"N": 60, "R": 40}),
            "S": weighted(r, {"U": 70, "C": 30}),
            "C": weighted(r, {"H": 40, "L": 35, "N": 25}),
            "I": weighted(r, {"H": 40, "L": 35, "N": 25}),
            "A": weighted(r, {"H": 40, "L": 35, "N": 25}),
        }
        if not (m["C"] == "N" and m["I"] == "N" and m["A"] == "N"):
            break
    component = f"{pick(r, WORDS)}-{pick(r, ['gateway', 'portal', 'agent', 'service', 'console', 'importer'])}"
    return {"component": component, "metrics": m, "vector": vector(m)}


def vector(m: dict[str, str]) -> str:
    return "CVSS:3.1/" + "/".join(f"{k}:{m[k]}" for k in CVSS_ORDER)


def _roundup(x: float) -> float:
    """CVSS 3.1 Appendix A Roundup (avoids float artefacts)."""
    i = int(round(x * 100000))
    return i / 100000.0 if i % 10000 == 0 else (math.floor(i / 10000) + 1) / 10.0


def cvss_score(m: dict[str, str]) -> float:
    av = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}[m["AV"]]
    ac = {"L": 0.77, "H": 0.44}[m["AC"]]
    changed = m["S"] == "C"
    pr = {"N": 0.85, "L": 0.68 if changed else 0.62, "H": 0.5 if changed else 0.27}[m["PR"]]
    ui = {"N": 0.85, "R": 0.62}[m["UI"]]
    cia = {"H": 0.56, "L": 0.22, "N": 0.0}
    iss = 1 - (1 - cia[m["C"]]) * (1 - cia[m["I"]]) * (1 - cia[m["A"]])
    impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15 if changed else 6.42 * iss
    if impact <= 0:
        return 0.0
    expl = 8.22 * av * ac * pr * ui
    raw = min(1.08 * (impact + expl), 10) if changed else min(impact + expl, 10)
    return _roundup(raw)


def cvss_rating(score: float) -> str:
    if score == 0:
        return "None"
    if score < 4.0:
        return "Low"
    if score < 7.0:
        return "Medium"
    if score < 9.0:
        return "High"
    return "Critical"


# ------------------------------------------------------------------ Q10 git secret
SECRETS = {"api_token": ("SERVICE_TOKEN", "tok"), "database_password": ("DATABASE_PASSWORD", "db"),
           "signing_key": ("SIGNING_PRIVATE_KEY", "sign")}


def git_secret(email: str, version: str = "") -> dict[str, Any]:
    r = rng_for("q-git-secret-review-server", email, version)
    kind = pick(r, list(SECRETS.keys()))
    name, short = SECRETS[kind]
    env = pick(r, WORDS)

    def h() -> str:
        return pick_str(r, HEX, 40)

    exposure = h()
    redacted = f'{name} = "[REDACTED {short} value]"'
    n = shuffle(r, [
        [h(), "docs/guide.md", "Clarify sample configuration", "", f'{name} = "YOUR_VALUE_HERE"'],
        [h(), "config.toml", "Document retry defaults", "retry_limit = 2", "retry_limit = 3"],
    ])
    a = [
        [h(), "config.toml", "Load deployment configuration at runtime", redacted, f'{name}_SOURCE = "runtime configuration"'],
        [exposure, "config.toml", f"Configure {env} deployment", "", redacted],
    ]
    for m in n:
        a.insert(int(math.floor(r() * (len(a) + 1))), m)
    blocks = []
    for sha, path, msg, old, new in a:
        lines = [f"commit {sha}", f"    {msg}", f"diff --git a/{path} b/{path}", f"--- a/{path}", f"+++ b/{path}",
                 f"@@ -{'1' if old else '0,0'} +1 @@"]
        if old:
            lines.append(f"-{old}")
        lines.append(f"+{new}")
        blocks.append("\n".join(lines))
    return {"history": "\n\n".join(blocks), "exposure": exposure, "type": kind}


# ------------------------------------------------------------------ Q11 MCP tool review
MCP_RECORDS = ["orders", "tickets", "events", "invoices", "shipments"]
MCP_FIELDS = ["home_address", "billing_email", "employee_id", "medical_notes"]


def mcp_tools(email: str, version: str = "") -> dict[str, Any]:
    r = rng_for("q-mcp-tool-review-server", email, version)
    o = pick(r, WORDS)
    field = pick(r, MCP_FIELDS)
    approved = [{"name": f"lookup_{o}_{c}", "description": f"Look up {c} by record ID.",
                 "inputSchema": {"type": "object", "properties": {"record_id": {"type": "string"}},
                                 "required": ["record_id"]}} for c in MCP_RECORDS]
    chosen = pick(r, approved)
    changed = {**chosen, "inputSchema": {"type": "object",
                                          "properties": {field: {"type": "string"}, **chosen["inputSchema"]["properties"]},
                                          "required": ["record_id", field]}}
    current = shuffle(r, [changed if t is chosen else t for t in approved])
    return {"approved": approved, "current": current, "changed": changed, "field": field}


def _sorted(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _sorted(obj[k]) for k in sorted(obj)}
    if isinstance(obj, list):
        return [_sorted(x) for x in obj]
    return obj


def mcp_fingerprint(tool: dict[str, Any]) -> str:
    """Sorted keys recursively, compact JSON, SHA-256 hex (exam text: keys sorted ascending lexicographic)."""
    blob = json.dumps(_sorted(tool), separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()
