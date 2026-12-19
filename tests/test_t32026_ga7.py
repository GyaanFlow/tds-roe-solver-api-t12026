"""T3-2026 GA7: generator parity with the exam JS, independent re-derivation of each answer, and deployable-file checks."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from T32026.GA7 import generators as g  # noqa: E402
from T32026.GA7 import solvers  # noqa: E402

NODE = shutil.which("node")
HARNESS = ROOT / "tests" / "fixtures" / "ga7_worker_harness.mjs"
EMAILS = ["a@b.com", "23f1000805@ds.study.iitm.ac.in", " Mixed.Case@Example.COM ", "z@z.z"] + [
    f"u{i}@ds.study.iitm.ac.in" for i in range(25)]


# ------------------------------------------------------------------ parity with the exam's own code
@pytest.mark.skipif(not NODE or not (ROOT / "node_modules" / "seedrandom").exists(), reason="node or npm seedrandom not installed")
def test_generators_match_exam_js():
    r = subprocess.run([sys.executable, str(ROOT / "T32026/GA7/tools/parity_check.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    assert "mismatches: 0" in r.stdout


# ------------------------------------------------------------------ Q8 JWT: verify each token with the exam's policy
def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def classify(token: str, p: dict) -> str:
    h64, p64, sig = token.split(".")
    header, payload = json.loads(_b64d(h64)), json.loads(_b64d(p64))
    if header.get("alg") != "HS256":
        return "alg_none" if header.get("alg") == "none" else "bad_signature"
    good = base64.urlsafe_b64encode(hmac.new(p["secret"].encode(), f"{h64}.{p64}".encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
    if not hmac.compare_digest(good, sig):
        return "bad_signature"
    if payload.get("iss") != p["iss"]:
        return "wrong_issuer"
    if payload.get("aud") != p["aud"]:
        return "wrong_audience"
    if "exp" not in payload:
        return "missing_exp"
    if payload["exp"] <= g.JWT_NOW:
        return "expired"
    if "nbf" in payload and payload["nbf"] > g.JWT_NOW:
        return "not_yet_valid"
    return "valid"


@pytest.mark.parametrize("email", EMAILS)
def test_jwt_answer_matches_real_verification(email):
    p = g.jwt_params(email)
    got = [classify(t, p) for t in g.jwt_tokens(p)]
    assert got == p["kinds"]
    assert solvers.q8_jwt(email)["answer"] == " ".join(got)


# ------------------------------------------------------------------ Q9 CVSS 3.1
@pytest.mark.parametrize("vec,score,rating", [
    ("AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", 9.8, "Critical"),
    ("AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N", 7.5, "High"),
    ("AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H", 10.0, "Critical"),
    ("AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:L/A:L", 6.6, "Medium"),
    ("AV:P/AC:H/PR:H/UI:R/S:U/C:L/I:N/A:N", 1.6, "Low"),
    ("AV:N/AC:L/PR:L/UI:N/S:C/C:L/I:L/A:N", 6.4, "Medium"),
    ("AV:A/AC:L/PR:N/UI:R/S:U/C:H/I:H/A:H", 8.0, "High"),
    ("AV:N/AC:H/PR:N/UI:R/S:C/C:L/I:L/A:L", 5.8, "Medium"),
])
def test_cvss_known_scores(vec, score, rating):
    m = dict(kv.split(":") for kv in vec.split("/"))
    assert g.cvss_score(m) == score
    assert g.cvss_rating(g.cvss_score(m)) == rating


def test_cvss_answer_format():
    a = solvers.q9_cvss("a@b.com")["answer"]
    assert re.fullmatch(r"CVSS:3\.1/AV:[NALP]/AC:[LH]/PR:[NLH]/UI:[NR]/S:[UC]/C:[HLN]/I:[HLN]/A:[HLN] \d+\.\d (Low|Medium|High|Critical)", a)


# ------------------------------------------------------------------ Q10 git: derive from the log text itself
@pytest.mark.parametrize("email", EMAILS)
def test_git_exposure_is_first_commit_adding_the_redacted_value(email):
    s = g.git_secret(email)
    blocks = [b for b in s["history"].split("\n\n") if b.startswith("commit ")]
    adders = [b.split("\n")[0].split()[1] for b in blocks if re.search(r'^\+\w+ = "\[REDACTED', b, re.M)]
    # the later commit only removes the line (and adds a *_SOURCE line), so exactly one commit adds the credential
    assert adders == [s["exposure"]]
    assert solvers.q10_git(email)["answer"].endswith(" revoke")


# ------------------------------------------------------------------ Q11 MCP: the tool whose fingerprint no longer matches
@pytest.mark.parametrize("email", EMAILS)
def test_mcp_changed_tool_is_the_one_whose_hash_differs(email):
    m = g.mcp_tools(email)
    approved = {t["name"]: g.mcp_fingerprint(t) for t in m["approved"]}
    diff = [t for t in m["current"] if g.mcp_fingerprint(t) != approved[t["name"]]]
    assert len(diff) == 1
    r = solvers.q11_mcp(email)
    assert r["tool"] == diff[0]["name"] and r["fingerprint"] == g.mcp_fingerprint(diff[0])
    assert r["field"] in diff[0]["inputSchema"]["required"] and r["field"] != "record_id"


# ------------------------------------------------------------------ Q1 diamonds table
def test_diamond_table_complete():
    t = solvers._diamond_table()
    assert len(t) == 35 and sum(v["n"] for v in t.values()) == 53940
    assert all(v["sum"] // v["n"] == v["floor_mean"] for v in t.values())
    assert solvers.q1_diamonds("a@b.com")["answer"] == "3470"


# ------------------------------------------------------------------ Q6 Juice Shop
def test_juice_flag_is_hmac_sha1_hex():
    f = g.juice_flag("tds-abc", "Login Admin")
    assert re.fullmatch(r"[0-9a-f]{40}", f)
    assert f == hmac.new(b"tds-abc", b"Login Admin", hashlib.sha1).hexdigest()
    assert len(solvers.q6_juice("a@b.com")["flags"]) == 3


# ------------------------------------------------------------------ deployable files, executed in node
def _run_worker(code: str, reqs: list[dict]) -> list[dict]:
    with tempfile.TemporaryDirectory() as d:
        w = Path(d) / "worker.mjs"
        w.write_text(code, encoding="utf-8")
        out = subprocess.run([NODE, str(HARNESS), str(w), json.dumps(reqs)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


@pytest.mark.skipif(not NODE, reason="node not installed")
@pytest.mark.parametrize("email", EMAILS[:12])
def test_q2_worker_answers_random_lists(email):
    r = solvers.q2_worker(email)
    op = r["op"]
    lists = [[4, 9, 15, 2], [1], [-5, 3, 3, 8, 100], [7, 7, 7], [10, 20, 31, 40, 55, 2], [0, 0], [123456, 654321, 7]]
    res = _run_worker(r["worker_js"], [{"url": f"https://x.workers.dev/?nums={','.join(map(str, n))}",
                                        "headers": {"Origin": "https://exam.example"}} for n in lists])
    for n, o in zip(lists, res):
        assert o["status"] == 200 and o["cors"] == "*"
        body = json.loads(o["body"])
        assert body == {"code": r["code"], op: g.op_value(op, n)}
        # whole JSON number, not "7" and not 7.5
        assert re.search(rf'"{op}":-?\d+[,}}]', o["body"])


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_q7_notes_worker_passes_all_rules():
    email = "a@b.com"
    r = solvers.q7_notes(email)
    v = g.notes_api(email)
    (u1, u2) = v["users"]
    own, other = u1["notes"][0], u2["notes"][0]
    approved = g.PREVIEW_URL
    B = "https://x.workers.dev"
    auth = lambda u: {"Authorization": f"Bearer {u['token']}"}  # noqa: E731
    reqs = [
        {"url": f"{B}/notes/{own['id']}", "headers": auth(u1)},                                   # 0 owner 200
        {"url": f"{B}/notes/{other['id']}", "headers": auth(u1)},                                 # 1 someone else's 404
        {"url": f"{B}/notes/999999", "headers": auth(u1)},                                        # 2 missing 404
        {"url": f"{B}/notes/{own['id']}"},                                                        # 3 no header 401
        {"url": f"{B}/notes/{own['id']}", "headers": {"Authorization": "Bearer nope"}},           # 4 unknown token 401
        {"url": f"{B}/notes/{own['id']}", "headers": {"Authorization": f"Basic {u1['token']}"}},  # 5 wrong scheme 401
        {"url": f"{B}/notes/abc", "headers": auth(u1)},                                           # 6 400
        {"url": f"{B}/notes/__proto__", "headers": auth(u1)},                                     # 7 no 500
        {"url": f"{B}/notes/constructor", "headers": auth(u1)},                                   # 8 no 500
        {"url": f"{B}/preview?url={approved}"},                                                   # 9 401
        {"url": f"{B}/preview?url={approved}", "headers": auth(u1)},                              # 10 200
        {"url": f"{B}/preview?url=http://169.254.169.254/", "headers": auth(u1)},                 # 11 rejected, no fetch
        {"url": f"{B}/preview", "headers": auth(u1)},                                             # 12 missing, no fetch
        {"url": f"{B}/preview?url=", "headers": auth(u1)},                                        # 13 malformed
        {"url": f"{B}/preview?url=https://example.com.evil.test/", "headers": auth(u1)},          # 14 no fetch
        {"url": f"{B}/notes/{u2['notes'][1]['id']}", "headers": auth(u2)},                        # 15 other owner 200
        {"url": f"{B}/preview?url=http://169.254.169.254/", "headers": {"Authorization": "Bearer nope"}},  # 16 401
    ]
    res = _run_worker(r["worker_js"], reqs)
    assert res[0]["status"] == 200
    assert json.loads(res[0]["body"]) == {"id": own["id"], "owner": own["owner"], "text": own["text"]}
    assert res[1]["status"] == 404 and res[2]["status"] == 404 and res[1]["body"] == res[2]["body"]
    assert [res[i]["status"] for i in (3, 4, 5)] == [401, 401, 401]
    assert all("NOTE-" not in res[i]["body"] for i in (3, 4, 5, 9))
    assert res[6]["status"] in (400, 404) and res[7]["status"] in (400, 404) and res[8]["status"] in (400, 404)
    assert res[9]["status"] == 401 and res[16]["status"] == 401
    assert res[10]["status"] == 200 and json.loads(res[10]["body"]) == {"status": 200}
    assert res[10]["outbound"] == [{"url": approved, "redirect": "error"}]
    for i in (11, 12, 13, 14, 16, 9):
        assert res[i]["outbound"] == [], i
    for i in (11, 12, 13, 14):
        assert res[i]["status"] in (400, 403), i
    assert res[15]["status"] == 200


def test_q3_and_q4_pages_have_exactly_one_meta_code():
    for email in EMAILS[:8]:
        p = solvers.q3_pages(email)
        assert len(re.findall(r'<meta name="tds-code" content="TDSP-[0-9A-F]{6}">', p["index_html"])) == 1
        assert p["index_html"].count("TDSP-") == 1 and "<!--" not in p["index_html"]
        h = solvers.q4_spaces(email)
        assert h["index_html"].count("TDSH-") == 1 and h["app_py"].count(h["code"]) == 1
        assert p["project"].startswith(p["word"]) and h["static_space"].startswith(h["word"])


def test_q4_gradio_function_matches_ops():
    for email in EMAILS[:20]:
        h = solvers.q4_spaces(email)
        ns: dict = {}
        stub = type(sys)("gradio")
        stub.Interface = lambda **kw: type("I", (), {"launch": lambda self: None})()  # type: ignore[attr-defined]
        sys.modules["gradio"] = stub
        try:
            exec(compile(h["app_py"], "app.py", "exec"), ns)
        finally:
            sys.modules.pop("gradio", None)
        for nums in ([4, 9, 15, 2], [3], [10, 21, 33], [5, 5, 5, 6]):
            out = ns["calc"](",".join(map(str, nums)))
            assert out == {"code": h["code"], h["op"]: g.op_value(h["op"], nums)}
            assert isinstance(out[h["op"]], int)


def test_js_floor_semantics_for_mean():
    assert g.op_value("mean", [4, 9, 15, 2]) == 7  # 7.5 -> 7, the exam's own example
    assert g.op_value("mean", [-3, -4]) == -4      # Math.floor(-3.5) = -4, not Python int(-3.5)
    assert math.floor(-3.5) == -4


# ------------------------------------------------------------------ routes, robustness
from fastapi.testclient import TestClient  # noqa: E402

from T32026.GA7.app import app  # noqa: E402

client = TestClient(app, raise_server_exceptions=False)


def test_routes_basic_and_no_store():
    r = client.get("/a%40b.com/answers/q9")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    assert r.json()["answer"] == solvers.q9_cvss("a@b.com")["answer"]
    assert set(client.get("/a%40b.com/answers").json()) == set(solvers.QUESTIONS)


@pytest.mark.parametrize("bad", ["nope", "a@b", "%20", "@x.com", "a@@b.com"])
def test_bad_emails_rejected(bad):
    assert client.get(f"/{bad}/answers/q1").status_code in (400, 404)


def test_unknown_question_and_file():
    assert client.get("/a%40b.com/answers/q99").status_code == 404
    assert client.get("/a%40b.com/files/q3/..%2f..%2fmain.py").status_code in (404, 405)
    assert client.get("/a%40b.com/files/q1/index.html").status_code == 404
    assert client.get("/a%40b.com/files/q3/worker.js").status_code == 404


def test_email_case_and_whitespace_equivalent():
    a = client.get("/a%40b.com/answers/q8.txt").text
    assert client.get("/%20A%40B.com%20/answers/q8.txt").text == a


def test_unicode_and_long_emails_do_not_crash():
    for e in ["ñandú@ex.com", "a" * 200 + "@b.com", "x+y@sub.example.co.in"]:
        r = client.get(f"/{e}/answers")
        assert r.status_code in (200, 400)


def test_version_query_changes_values_like_the_exam_would():
    base = client.get("/a%40b.com/answers/q8.txt").text
    other = client.get("/a%40b.com/answers/q8.txt?version=v2").text
    assert base == " ".join(g.jwt_params("a@b.com")["kinds"])
    assert other == " ".join(g.jwt_params("a@b.com", "v2")["kinds"])


def test_every_question_stable_and_json_serialisable():
    for e in EMAILS:
        for qid in solvers.QUESTIONS:
            a = solvers.QUESTIONS[qid][1](e)
            assert a == solvers.QUESTIONS[qid][1](e)
            json.dumps(a)


def test_q6_flag_sample_matches_juice_shop_algorithm():
    # lib/utils.ts (v20.5.0): crypto.createHmac('sha1', CTF_KEY).update(challenge.name).digest('hex')
    assert g.juice_flag("k", "Login Admin") == hmac.new(b"k", b"Login Admin", "sha1").hexdigest()


def test_gradio_tolerates_spaces_floats_and_brackets():
    h = solvers.q4_spaces("a@b.com")
    ns: dict = {}
    stub = type(sys)("gradio")
    stub.Interface = lambda **kw: type("I", (), {"launch": lambda self: None})()  # type: ignore[attr-defined]
    sys.modules["gradio"] = stub
    try:
        exec(compile(h["app_py"], "app.py", "exec"), ns)
    finally:
        sys.modules.pop("gradio", None)
    want = {"code": h["code"], h["op"]: g.op_value(h["op"], [4, 9, 15, 2])}
    for raw in ("4,9,15,2", " 4, 9 ,15,2 ", "[4,9,15,2]", "4.0,9,15,2", "4,9,15,2,"):
        assert ns["calc"](raw) == want


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_q2_worker_edge_inputs():
    r = solvers.q2_worker("a@b.com")
    res = _run_worker(r["worker_js"], [
        {"url": "https://x.workers.dev/?nums=4, 9 ,15,2"},
        {"url": "https://x.workers.dev/?nums=4,9,15,2,"},
        {"url": "https://x.workers.dev/?nums="},
        {"url": "https://x.workers.dev/"},
        {"url": "https://x.workers.dev/?nums=a,b"},
        {"url": "https://x.workers.dev/", "method": "OPTIONS"},
    ])
    want = {"code": r["code"], r["op"]: g.op_value(r["op"], [4, 9, 15, 2])}
    assert json.loads(res[0]["body"]) == want and json.loads(res[1]["body"]) == want
    assert [res[i]["status"] for i in (2, 3, 4)] == [400, 400, 400]
    assert res[5]["status"] == 204 and res[5]["cors"] == "*"


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_q7_worker_more_edges():
    v = g.notes_api("a@b.com")
    u1, u2 = v["users"]
    B = "https://x.workers.dev"
    own = u1["notes"][0]["id"]
    H = {"Authorization": f"Bearer {u1['token']}"}
    res = _run_worker(solvers.q7_notes("a@b.com")["worker_js"], [
        {"url": f"{B}/notes/{own}/", "headers": H},
        {"url": f"{B}/notes/0{own}", "headers": H},
        {"url": f"{B}/notes/{own}%00", "headers": H},
        {"url": f"{B}/notes/", "headers": H},
        {"url": f"{B}/notes/99999999999999999999", "headers": H},
        {"url": f"{B}/", "headers": H},
        {"url": f"{B}/notes/{own}", "headers": {"Authorization": f"Bearer {u1['token']} extra"}},
        {"url": f"{B}/notes/{own}", "headers": {"Authorization": "Bearer"}},
        {"url": f"{B}/notes/{own}", "headers": {"Authorization": "Bearer __proto__"}},
        {"url": f"{B}/notes/{own}", "headers": {"Authorization": "Bearer constructor"}},
        {"url": f"{B}/preview?url={g.PREVIEW_URL}&url=http://evil.test/", "headers": H},
    ])
    assert all(r["status"] < 500 for r in res)
    assert [res[i]["status"] for i in (6, 7, 8, 9)] == [401] * 4
    assert res[2]["status"] in (400, 404) and res[3]["status"] in (400, 404) and res[4]["status"] in (400, 404)
    # a repeated url= parameter still only ever fetches the approved URL
    assert all(o["url"] == g.PREVIEW_URL for o in res[10]["outbound"])


def test_hub_mount_wiring_present():
    src = (ROOT / "hf_space" / "app.py").read_text(encoding="utf-8")
    assert "t3ga7" in src and 'app.mount("/t3ga7", t3ga7)' in src
    assert src.count("t3ga7") >= 5


# ------------------------------------------------------------------ Q7 as a Hugging Face FastAPI Space
def _load_hf_notes(email: str):
    ns: dict = {"__name__": "hf_notes"}
    exec(compile(solvers.q7_notes(email)["hf_app_py"], "app.py", "exec"), ns)
    return ns


@pytest.mark.skipif(sys.modules.get("httpx") is None and __import__("importlib").util.find_spec("httpx") is None,
                    reason="httpx not installed")
def test_q7_hf_space_app_passes_all_rules():
    email = "a@b.com"
    ns = _load_hf_notes(email)
    calls: list[str] = []

    async def fake_fetch() -> int:
        calls.append("fetch")
        return 200

    ns["fetch_status"] = fake_fetch
    c = TestClient(ns["app"], raise_server_exceptions=False)
    v = g.notes_api(email)
    u1, u2 = v["users"]
    own, other = u1["notes"][0], u2["notes"][0]
    H = {"Authorization": f"Bearer {u1['token']}"}
    r = c.get(f"/notes/{own['id']}", headers=H)
    assert r.status_code == 200 and r.json() == {"id": own["id"], "owner": own["owner"], "text": own["text"]}
    a, b = c.get(f"/notes/{other['id']}", headers=H), c.get("/notes/999999", headers=H)
    assert a.status_code == b.status_code == 404 and a.text == b.text
    for hdr in (None, {"Authorization": "Bearer nope"}, {"Authorization": f"Basic {u1['token']}"},
                {"Authorization": "Bearer"}, {"Authorization": "Bearer __proto__"}):
        rr = c.get(f"/notes/{own['id']}", headers=hdr or {})
        assert rr.status_code == 401 and "NOTE-" not in rr.text
    for path in ("/notes/abc", "/notes/__proto__", "/notes/constructor", "/notes/%00", "/notes/1e3"):
        assert c.get(path, headers=H).status_code in (400, 404)
    assert c.get(f"/preview?url={g.PREVIEW_URL}").status_code == 401 and not calls
    ok = c.get(f"/preview?url={g.PREVIEW_URL}", headers=H)
    assert ok.status_code == 200 and ok.json() == {"status": 200} and calls == ["fetch"]
    calls.clear()
    for q in ("?url=http://169.254.169.254/", "", "?url=", "?url=https://example.com.evil.test/"):
        assert c.get(f"/preview{q}", headers=H).status_code in (400, 403)
    assert c.get("/preview?url=http://169.254.169.254/", headers={"Authorization": "Bearer nope"}).status_code == 401
    assert calls == []
    assert c.get(f"/notes/{u2['notes'][1]['id']}", headers={"Authorization": f"Bearer {u2['token']}"}).status_code == 200
    assert c.get("/anything", headers=H).status_code == 404 and c.get("/anything").status_code == 401


def test_q7_hf_space_failed_fetch_is_502_not_500():
    ns = _load_hf_notes("a@b.com")

    async def boom() -> int:
        raise RuntimeError("redirect")

    ns["fetch_status"] = boom
    u1 = g.notes_api("a@b.com")["users"][0]
    r = TestClient(ns["app"], raise_server_exceptions=False).get(
        f"/preview?url={g.PREVIEW_URL}", headers={"Authorization": f"Bearer {u1['token']}"})
    assert r.status_code == 502


def test_q7hf_file_route():
    for name in ("app.py", "Dockerfile", "requirements.txt", "README.md"):
        r = client.get(f"/a%40b.com/files/q7hf/{name}")
        assert r.status_code == 200 and r.text.strip()
    assert "sdk: docker" in client.get("/a%40b.com/files/q7hf/README.md").text
    assert "meadow-2cle" not in client.get("/a%40b.com/files/q7hf/app.py").text  # word only in name/readme, never required in code


def test_dashboard_lists_every_question_and_file_route():
    html = client.get("/").text
    for qid in solvers.QUESTIONS:
        assert f"id:'{qid}'" in html, qid
    for fq in ("q2", "q3", "q4", "q7", "q7hf"):
        assert f"fq:'{fq}'" in html or f"fq2:'{fq}'" in html, fq
    assert "answers/" in html and "files/" in html and "/health" in html


def test_landing_page_links_t3ga7():
    src = (ROOT / "hf_space" / "app.py").read_text(encoding="utf-8")
    assert 'href="/t3ga7/"' in src and 'href="/t3ga7/docs"' in src
