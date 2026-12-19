"""Compare generators.py with the exam's own code on npm seedrandom. Run from the repo root."""
import json, subprocess, sys
from pathlib import Path
root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root))
from T32026.GA7 import generators as g

EMAILS = ["a@b.com", "23f1000805@ds.study.iitm.ac.in", " Mixed.Case@Example.COM ", "x@y.io", "student1@ds.study.iitm.ac.in",
          "z@z.z", "long.name.with.dots+tag@sub.domain.example.org", "n1@ds.study.iitm.ac.in", "n2@ds.study.iitm.ac.in", "n3@ds.study.iitm.ac.in"] \
         + [f"u{i}@ds.study.iitm.ac.in" for i in range(40)]
out = subprocess.run(["node", str(root / "T32026/GA7/tools/ref_generators.js"), json.dumps(EMAILS)], capture_output=True, text=True, cwd=root, check=True).stdout
ref = json.loads(out)
bad = 0
def eq(label, e, a, b):
    global bad
    if a != b:
        bad += 1
        print("MISMATCH", label, e, json.dumps(a)[:200], json.dumps(b)[:200])
for e in EMAILS:
    r = ref[e]
    eq("diamonds", e, g.diamonds(e), r["diamonds"])
    eq("cf", e, g.cf_worker(e), r["cf"])
    eq("pages", e, g.cf_pages(e), r["pages"])
    eq("hf", e, g.hf_spaces(e), r["hf"])
    eq("telegram", e, g.telegram(e), r["telegram"])
    j = g.juice_shop(e); eq("juice", e, j, r["juice"])
    n = g.notes_api(e); eq("notes", e, {k: n[k] for k in ("word", "code", "users")}, {k: r["notes"][k] for k in ("word", "code", "users")})
    p = g.jwt_params(e)
    eq("jwt", e, {k: p[k] for k in ("secret", "aud", "iss", "otherAud", "otherIss", "otherSecret", "kinds", "subjects", "offsets", "flip")},
       {k: r["jwt"][k] for k in ("secret", "aud", "iss", "otherAud", "otherIss", "otherSecret", "kinds", "subjects", "offsets", "flip")})
    eq("jwtTokens", e, g.jwt_tokens(p), r["jwtTokens"])
    c = g.cvss(e); eq("cvss", e, {k: c[k] for k in ("component", "metrics", "vector")}, {k: r["cvss"][k] for k in ("component", "metrics", "vector")})
    s = g.git_secret(e); eq("git", e, {k: s[k] for k in ("history", "exposure", "type")}, {k: r["git"][k] for k in ("history", "exposure", "type")})
    m = g.mcp_tools(e); eq("mcp", e, {"approved": m["approved"], "current": m["current"], "field": m["field"]}, {"approved": r["mcp"]["approved"], "current": r["mcp"]["current"], "field": r["mcp"]["field"]})
    eq("mcp-fp", e, g.mcp_fingerprint(m["changed"]), r["mcp"]["fingerprint"])
print("emails:", len(EMAILS), "mismatches:", bad)
sys.exit(1 if bad else 0)
