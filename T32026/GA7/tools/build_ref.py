"""Build tools/ref_generators.js: the exam's own generator functions, sliced verbatim from the exam bundle,
so tests can compare the Python port with the real code running on npm `seedrandom`.
Usage: python tools/build_ref.py   (run from T32026/GA7)"""
import re
from pathlib import Path

here = Path(__file__).resolve().parent.parent
src = (here / "exam-tds-2026-09-ga7.js").read_text(encoding="utf-8")


def between(start: str, end: str) -> str:
    i = src.index(start)
    j = src.index(end, i)
    return src[i:j]


R = re.search(r'R=(\[\"amber\"[^\]]*\])', src).group(1)
parts = [
    'const seedrandom = require("seedrandom/seedrandom.js");',
    f"const R = {R};",
    'const uo=t=>String(t??"").trim().toLowerCase(), C=(t,s,r="")=>seedrandom(`${t}#${uo(s)}#${r}`), $=(t,s)=>s[Math.floor(t()*s.length)];',
    '_ = (t,s,r)=>Array.from({length:r},()=>$(t,s)).join("");',
    'const J="0123456789abcdef", Y="abcdefghijklmnopqrstuvwxyz0123456789";',
    between("function M(t,s)", "function ee("),
    # Q2 / Q4 operations table
    "const D=" + between("D={sum:", ";X=") .split("D=", 1)[1] + ";",
    between("function Ve(", "var Ye,po"),
    'const po="q-cf-worker-deploy-server", fo=R, go="abcdefghijklmnopqrstuvwxyz0123456789", wo="0123456789ABCDEF"; const Ye={default:seedrandom};',
    between("function Qe(", "var Ze,vo"),
    'const vo="q-cf-pages-deploy-server", xo=R, ko=go, $o=wo; const Ze={default:seedrandom};',
    between("function rt(", "var ot,Ao"),
    'const Ao="q-hf-spaces-deploy-server", Co=R, Oo=go, _o=wo; const ot={default:seedrandom};',
    between("function lt(", "var ct,jo"),
    'const jo="q-telegram-bot-server", it=Y; const ct={default:seedrandom};',
    between("function mt(", "var No,fe"),
    'const No="q-juice-shop-flags-server"; const qo=[["Confidential Document","Exposed Metrics","Error Handling"],["Login Admin","Password Strength","View Basket"],["Forged Feedback","Database Schema","User Credentials"]];',
    between("function yt(", "function vt("),
    'const Mo="q-fix-idor-api-server", Ho=["asha","ravi","meera","kiran","tara","nikhil","isha","dev","anika","omar"];',
    between("function Tt(", "var zo,ye"),
    'const zo="q-jwt-triage-server", Et=["valid","expired","not_yet_valid","wrong_audience","wrong_issuer","bad_signature","alg_none","missing_exp"], F=Date.UTC(2026,11,15,10,0,0)/1e3, K=8, be=new TextEncoder(), At=t=>btoa(String.fromCharCode(...t)).replace(/\\+/g,"-").replace(/\\//g,"_").replace(/=+$/,""), P=t=>At(be.encode(JSON.stringify(t)));',
    between("function jt(", "var Jo,oe"),
    'const Jo="q-cvss-score-server"; const Lt=["AV","AC","PR","UI","S","C","I","A"]; const Fo=t=>`CVSS:3.1/${Lt.map(s=>`${s}:${t[s]}`).join("/")}`;',
    between("function Mt(", "var Vo,Ut"),
    'const Vo="q-git-secret-review-server", Ut={api_token:["SERVICE_TOKEN","tok"],database_password:["DATABASE_PASSWORD","db"],signing_key:["SIGNING_PRIVATE_KEY","sign"]};',
    between("function zt(", "var Zo,Qo"),
    'const Zo="q-mcp-tool-review-server", Qo=["orders","tickets","events","invoices","shipments"], er=["home_address","billing_email","employee_id","medical_notes"];',
    "const diamonds = (email, v='') => { const d=C('q-diamond-price-mean', email, v); const cuts=['Fair','Good','Very Good','Premium','Ideal'], colors=['D','E','F','G','H','I','J']; return {cut:cuts[Math.floor(d()*cuts.length)], color:colors[Math.floor(d()*colors.length)]}; };",
    """
(async () => {
  const emails = JSON.parse(process.argv[2]);
  const out = {};
  for (const email of emails) {
    const jw = Tt(email, "");
    out[email] = {
      diamonds: diamonds(email),
      cf: Ve(email, ""), pages: Qe(email, ""), hf: rt(email, ""), telegram: lt(email, ""),
      juice: mt(email, ""), notes: yt(email, ""), jwt: jw, jwtTokens: await Ct(jw),
      cvss: jt(email, ""), git: Mt(email, ""),
      mcp: await (async () => { const z = zt(email, ""); return {...z, fingerprint: await Wt(z.changed)}; })(),
    };
  }
  console.log(JSON.stringify(out));
})();
""",
]
(here / "tools" / "ref_generators.js").write_text("\n".join(parts), encoding="utf-8")
print("ok")
