"""Console solver landing page and solver.js endpoint for GA8."""
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, Response
from pathlib import Path

router = APIRouter()
_SOLVER_JS = (Path(__file__).parent / "console_solver.js").read_text(encoding="utf-8")


@router.get("/", response_class=HTMLResponse)
async def landing():
    return _LANDING_HTML


@router.get("/solver.js")
async def solver_js(request: Request):
    return Response(content=_SOLVER_JS, media_type="application/javascript")


_LAUNCHER = (
    "fetch('https://23f1000805-tds-roe-solver-api-t12026.hf.space"
    "/t3ga8/console/solver.js').then(r=>r.text()).then(eval)"
)

_LANDING_HTML = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>GA8 Auto-Solver · Guide</title>
  <meta name="description" content="One-paste browser-console solver for TDS T3-2026 GA8 — 10 questions, 17 marks. By Gaurav Tomar (GT Indian).">
  <style>
    :root{
      --bg:#0b0e1a; --card:#121734; --card2:#0f1430; --line:#242c54;
      --txt:#e7e9f3; --mut:#9aa3cc; --mut2:#6f78a6;
      --g1:#7c3aed; --g2:#db2777; --g3:#f97316; --ok:#4ade80; --info:#60a5fa; --warn:#fcd34d;
    }
    *{margin:0;padding:0;box-sizing:border-box}
    html{scroll-behavior:smooth}
    body{font-family:'Segoe UI',system-ui,-apple-system,sans-serif;background:
      radial-gradient(1100px 600px at 80% -10%,rgba(124,58,237,.18),transparent 60%),
      radial-gradient(900px 500px at -10% 10%,rgba(219,39,119,.14),transparent 55%),var(--bg);
      color:var(--txt);min-height:100vh;line-height:1.55;padding:28px 18px 60px}
    .wrap{max-width:760px;margin:0 auto}
    a{color:#c4b5fd;text-decoration:none} a:hover{text-decoration:underline}

    /* hero */
    .hero{text-align:center;padding:22px 20px 26px;border-radius:22px;position:relative;overflow:hidden;
      background:linear-gradient(135deg,var(--g1),var(--g2) 55%,var(--g3));margin-bottom:22px;
      box-shadow:0 20px 60px rgba(124,58,237,.35)}
    .hero .fire{font-size:40px}
    .hero h1{font-size:30px;font-weight:800;letter-spacing:.3px;margin:4px 0 2px}
    .hero .ver{display:inline-block;font-size:12px;font-weight:700;background:rgba(0,0,0,.22);
      padding:3px 10px;border-radius:999px;vertical-align:middle;margin-left:8px}
    .hero p{color:rgba(255,255,255,.92);font-size:14px;margin-top:4px}
    .chips{display:flex;gap:7px;justify-content:center;flex-wrap:wrap;margin-top:14px}
    .chip{background:rgba(0,0,0,.22);padding:6px 12px;border-radius:999px;font-size:12.5px;font-weight:600;color:#fff}
    .chip a{color:#fff;text-decoration:underline}

    .warn{background:#1c1400;border:1px solid #6b4e00;border-radius:12px;padding:12px 16px;
      margin-bottom:20px;font-size:13px;color:var(--warn)}

    .card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:22px 22px 20px;margin-bottom:18px}
    .card h2{font-size:17px;margin-bottom:4px;display:flex;align-items:center;gap:9px}
    .card h2 .n{width:26px;height:26px;border-radius:8px;display:inline-flex;align-items:center;justify-content:center;
      font-size:13px;font-weight:800;color:#fff;background:linear-gradient(135deg,var(--g1),var(--g2))}
    .card .lead{color:var(--mut);font-size:13px;margin:2px 0 14px 35px}

    .step{display:flex;gap:13px;margin-bottom:15px}
    .step:last-child{margin-bottom:0}
    .sn{flex:none;width:26px;height:26px;border-radius:50%;background:var(--card2);border:1px solid var(--line);
      color:var(--txt);display:flex;align-items:center;justify-content:center;font-weight:700;font-size:13px}
    .st{flex:1;font-size:13.5px;color:var(--txt)}
    .st small{color:var(--mut);font-size:12px}
    kbd{background:#0a0e22;border:1px solid var(--line);border-bottom-width:2px;border-radius:6px;
      padding:1px 7px;font-size:12px;font-family:inherit;color:#cdd3f7}

    pre{background:#070a18;border:1px solid var(--line);border-radius:10px;padding:15px 14px;margin:10px 0 6px;
      font-size:12.5px;overflow-x:auto;white-space:pre-wrap;word-break:break-all;position:relative;cursor:pointer;
      font-family:'Cascadia Code',Consolas,monospace;color:#a5d6ff}
    pre:hover{border-color:#3a4280}
    pre::after{content:'📋 Copy';position:absolute;top:8px;right:10px;font-size:11px;color:var(--mut);
      background:var(--card);padding:2px 7px;border-radius:6px;border:1px solid var(--line)}
    pre.copied::after{content:'✓ Copied!';color:var(--ok);border-color:#1f6f52}

    .btnrow{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin-top:6px}
    .bx{background:var(--card2);border:1px solid var(--line);border-radius:11px;padding:12px 13px}
    .bx .t{font-weight:700;font-size:13px;margin-bottom:3px}
    .bx .d{font-size:11.8px;color:var(--mut);line-height:1.45}
    .bx.solve{border-color:#4b2e86} .bx.save{border-color:#1f6f52} .bx.check{border-color:#7a5a16}

    .ql{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:6px}
    .q{padding:9px 12px;border-radius:9px;font-size:12.5px;border:1px solid var(--line);background:var(--card2);
      display:flex;justify-content:space-between;align-items:center}
    .q .dot{margin-right:7px} .q .w{color:var(--mut);font-size:11.5px}
    .solved .dot{color:var(--ok)} .service .dot{color:var(--info)}
    .legend{margin-top:11px;font-size:12px;color:var(--mut)}

    ul.ticks{list-style:none;font-size:13px}
    ul.ticks li{padding:5px 0 5px 24px;position:relative}
    ul.ticks li::before{content:'✓';position:absolute;left:0;color:var(--ok);font-weight:700}

    /* farewell */
    .bye{position:relative;overflow:hidden;text-align:center;border-radius:20px;padding:30px 24px 26px;margin-top:6px;
      background:linear-gradient(160deg,#1b0f3a,#2a0f3d 55%,#3d1026);border:1px solid #3a2360}
    .bye .halo{position:absolute;left:50%;top:40%;transform:translate(-50%,-50%);width:520px;height:520px;border-radius:50%;
      filter:blur(70px);opacity:.33;background:conic-gradient(from 0deg,#f97316,#db2777,#a855f7,#22d3ee,#f97316);
      animation:spin 16s linear infinite;pointer-events:none}
    @keyframes spin{to{transform:translate(-50%,-50%) rotate(360deg)}}
    .bye .inner{position:relative}
    .bye .cap{font-size:46px;animation:bob 2.6s ease-in-out infinite}
    @keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}
    .bye h2{font-size:25px;font-weight:800;margin:6px 0 2px;border:none;justify-content:center;
      background:linear-gradient(90deg,#f97316,#db2777,#a855f7,#22d3ee,#f97316);background-size:220% auto;
      -webkit-background-clip:text;background-clip:text;color:transparent;animation:shine 5s linear infinite}
    @keyframes shine{to{background-position:220% center}}
    .bye .sub{color:#e9d5ff;font-size:13.5px}
    .terms{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin:16px 0 12px}
    .term{padding:7px 12px;border-radius:12px;font-size:12px;font-weight:700;background:rgba(255,255,255,.08);
      border:1px solid rgba(255,255,255,.16)}
    .term.last{background:linear-gradient(135deg,#db2777,#f97316);border-color:transparent;box-shadow:0 8px 24px rgba(219,39,119,.4)}
    .bye p.msg{font-size:13px;color:#dcd8f0;max-width:520px;margin:4px auto}
    .bye .sign{font-size:14px;font-weight:700;color:#fde68a;margin-top:12px}
    .bye .links{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin:18px 0 4px}
    .bye .links a{padding:9px 15px;border-radius:11px;font-size:12.5px;font-weight:600;color:#fff;text-decoration:none;
      background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.18);transition:.15s}
    .bye .links a:hover{background:rgba(255,255,255,.22);transform:translateY(-2px)}
    .celebrate{margin-top:14px;cursor:pointer;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2);
      color:#fff;font-weight:600;font-size:12.5px;padding:9px 16px;border-radius:11px}
    .celebrate:hover{background:rgba(255,255,255,.22)}
    .confetti{position:fixed;inset:0;pointer-events:none;overflow:hidden;z-index:50}
    .confetti i{position:absolute;top:-20px;width:9px;height:14px;animation:fall linear forwards}
    @keyframes fall{0%{transform:translateY(-10vh) rotate(0)}100%{transform:translateY(110vh) rotate(720deg);opacity:.85}}

    .foot{text-align:center;color:var(--mut2);font-size:12px;margin-top:26px;line-height:1.7}
    @media(max-width:520px){.ql,.btnrow{grid-template-columns:1fr}.hero h1{font-size:24px}}
  </style>
</head>
<body>
  <div class="wrap">

    <div class="hero">
      <div class="fire">🔥</div>
      <h1>GA8 Auto-Solver <span class="ver">v4.2.0</span></h1>
      <p>TDS T3&nbsp;2026 · Graded Assignment 8 · 10 questions · 17 marks</p>
      <p style="font-size:13px;opacity:.9">One paste in your browser console — it fills every answer for you.</p>
      <div class="chips">
        <span class="chip">👨‍💻 Gaurav Tomar · “GT Indian” 🇮🇳</span>
        <span class="chip"><a href="https://www.linkedin.com/in/gaurav-tomar-630b2a316/" target="_blank" rel="noopener">💼 LinkedIn</a></span>
        <span class="chip">GitHub <a href="https://github.com/GyaanFlow" target="_blank" rel="noopener">@GyaanFlow</a></span>
      </div>
    </div>

    <div class="warn">
      <strong>⚠ Independent student tool — not the official assignment, and not affiliated with IIT Madras.</strong>
      It computes your own personalised answers live; it never hardcodes marks. Read
      <a href="solver.js" target="_blank">solver.js</a> before you paste it, and use it to learn, not to cheat yourself.
    </div>

    <!-- QUICK START -->
    <div class="card">
      <h2><span class="n">1</span> Quick start — 4 steps</h2>
      <div class="lead">From zero to every box filled in about a minute.</div>
      <div class="step"><div class="sn">1</div><div class="st">
        Open the exam page and sign in with your IITM email:<br>
        <a href="https://exam.sanand.workers.dev/tds-2026-09-ga8" target="_blank" rel="noopener">exam.sanand.workers.dev/tds-2026-09-ga8</a>
      </div></div>
      <div class="step"><div class="sn">2</div><div class="st">
        Open DevTools with <kbd>F12</kbd> (or <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>I</kbd>, Mac <kbd>Cmd</kbd>+<kbd>Opt</kbd>+<kbd>I</kbd>)
        and click the <strong>Console</strong> tab.
      </div></div>
      <div class="step"><div class="sn">3</div><div class="st">
        Paste this one line and press <kbd>Enter</kbd> (click the box to copy):
        <pre id="launcher" onclick="copyEl(this)">LAUNCHER_PLACEHOLDER</pre>
        <small>If the console says “pasting is not allowed”, type <kbd>allow pasting</kbd> first, then paste again.</small>
      </div></div>
      <div class="step"><div class="sn">4</div><div class="st">
        A control panel appears on the right. Click <strong>▶ Solve All</strong>, let it run, then on the exam page
        hit each question’s <strong>Check</strong> and <strong>Save</strong> — or use <strong>💾 Save All</strong> in the panel.
      </div></div>
    </div>

    <!-- BUTTONS -->
    <div class="card">
      <h2><span class="n">2</span> The control panel buttons</h2>
      <div class="lead">Everything is one click. Each question card also shows a live status dot and its result.</div>
      <div class="btnrow">
        <div class="bx solve"><div class="t">▶ Solve All</div><div class="d">Runs every solver in order and fills each answer box on the exam page.</div></div>
        <div class="bx save"><div class="t">💾 Save All</div><div class="d">Clicks every <em>Save</em> button on the exam page. Safe to run anytime.</div></div>
        <div class="bx check"><div class="t">✓ Check All</div><div class="d">Clicks every <em>Check</em> button. Asks first — checks are limited (esp. Q1/Q2, a few per 24h).</div></div>
        <div class="bx"><div class="t">📋 Copy All Answers</div><div class="d">Copies every filled answer to your clipboard as a JSON backup.</div></div>
        <div class="bx"><div class="t">– / + Minimize</div><div class="d">Collapses the panel to just its title bar so it stays out of your way.</div></div>
        <div class="bx"><div class="t">Per-question cards</div><div class="d">Click any single card to solve just that question; watch its dot go ⏳→✓.</div></div>
      </div>
    </div>

    <!-- AI PIPE -->
    <div class="card">
      <h2><span class="n">3</span> Get a free AI Pipe token <span style="font-size:12px;color:var(--mut);font-weight:400">(only Q5 needs it)</span></h2>
      <div class="lead">Q5 “Spec Game” runs an AI interview, so it needs an LLM token. It’s free with your IITM login.</div>
      <div class="step"><div class="sn">1</div><div class="st">Open <a href="https://aipipe.org/login" target="_blank" rel="noopener">aipipe.org/login</a> in a new tab.</div></div>
      <div class="step"><div class="sn">2</div><div class="st">Sign in with <strong>Google</strong>, using your IITM student email.</div></div>
      <div class="step"><div class="sn">3</div><div class="st">Copy the <strong>token</strong> shown on your dashboard.</div></div>
      <div class="step"><div class="sn">4</div><div class="st">Paste it when the solver asks — it’s remembered for the rest of your session, so you only do this once.</div></div>
    </div>

    <!-- WHAT IT SOLVES -->
    <div class="card">
      <h2><span class="n">4</span> What it solves — all 10 questions</h2>
      <div class="ql">
        <div class="q solved"><span><span class="dot">●</span>Q1 Burn Notice</span><span class="w">1m</span></div>
        <div class="q solved"><span><span class="dot">●</span>Q2 Phish Desk</span><span class="w">1m</span></div>
        <div class="q solved"><span><span class="dot">●</span>Q3 Deep Research</span><span class="w">1m</span></div>
        <div class="q solved"><span><span class="dot">●</span>Q4 Formaliser</span><span class="w">2m</span></div>
        <div class="q solved"><span><span class="dot">●</span>Q5 Spec Game</span><span class="w">2m</span></div>
        <div class="q service"><span><span class="dot">●</span>Q6 Ledger</span><span class="w">2m</span></div>
        <div class="q service"><span><span class="dot">●</span>Q7 Merkle</span><span class="w">2m</span></div>
        <div class="q service"><span><span class="dot">●</span>Q8 Codebreaker</span><span class="w">2m</span></div>
        <div class="q service"><span><span class="dot">●</span>Q9 Skill Quest</span><span class="w">2m</span></div>
        <div class="q solved"><span><span class="dot">●</span>Q10 Tiniest Brain</span><span class="w">2m</span></div>
      </div>
      <p class="legend"><span style="color:var(--ok)">●</span> solved right on the exam page &nbsp;·&nbsp;
        <span style="color:var(--info)">●</span> answered via the live helper API</p>
    </div>

    <!-- TIPS -->
    <div class="card">
      <h2><span class="n">5</span> Good to know</h2>
      <ul class="ticks">
        <li><strong>Q2 pauses ~15s</strong> while it reads the phishing link images with OCR — that’s normal.</li>
        <li><strong>Checks are limited.</strong> Q1 and Q2 allow only a few grader checks per 24h — don’t spam <em>Check All</em>.</li>
        <li><strong>Q10 trains locally.</strong> It gives you your characters; finish by running
          <code>uv run tiniest-brain-starter.py &lt;chars&gt;</code> on your machine.</li>
        <li><strong>Always review</strong> each answer before you Save — the solver computes <em>your</em> personalised values, but you own the submission.</li>
        <li>Everything is <strong>same-origin</strong>: your credentials never leave the exam page / the helper API.</li>
      </ul>
    </div>

    <!-- FAREWELL -->
    <div class="bye">
      <div class="halo"></div>
      <div class="inner">
        <div class="cap">🎓</div>
        <h2>Thank you, TDS ❤️</h2>
        <div class="sub">5 terms. One unforgettable journey.</div>
        <div class="terms">
          <span class="term">Term 1</span><span class="term">Term 2</span><span class="term">Term 3</span>
          <span class="term">Term 4</span><span class="term last">Term 5 🏁</span>
        </div>
        <p class="msg">
          This is the <strong>last GA8</strong> — T3&nbsp;2026, my <strong>5th and final term</strong> at
          <strong>IIT Madras BS</strong>. From my first ROE to this one, every assignment made me build a little more,
          break a little less, and learn a lot. I built this solver so the exam feels a little lighter for the next person.
          If it helped you — that’s the whole point. 🙌
        </p>
        <div class="sign">— Gaurav Tomar · “GT Indian” 🇮🇳</div>
        <div class="links">
          <a href="https://www.linkedin.com/in/gaurav-tomar-630b2a316/" target="_blank" rel="noopener">💼 LinkedIn</a>
          <a href="https://github.com/GyaanFlow" target="_blank" rel="noopener">🐙 GitHub</a>
          <a href="https://github.com/GyaanFlow/tds-roe-solver-t12026" target="_blank" rel="noopener">🔧 The Solver</a>
        </div>
        <button class="celebrate" onclick="party()">🎉 Celebrate with me</button>
        <p style="font-size:11.5px;color:#a79cce;margin-top:16px">
          Solve every question in the panel and this farewell pops up on the exam page too.<br>
          Keep building. Keep sharing. 🚀 — GT Indian
        </p>
      </div>
    </div>

    <div class="foot">
      GA8 Auto-Solver · <a href="https://23f1000805-tds-roe-solver-api-t12026.hf.space/t3ga8" target="_blank">Live helper API</a>
      · <a href="solver.js" target="_blank">solver.js</a><br>
      Educational automation for the TDS ROE. Use responsibly.
    </div>
  </div>

  <script>
    document.getElementById('launcher').textContent = LAUNCHER_JSON;
    function copyEl(el){
      navigator.clipboard.writeText(el.textContent).then(()=>{
        el.classList.add('copied'); setTimeout(()=>el.classList.remove('copied'),1600);
      });
    }
    function party(){
      const colors=['#f97316','#db2777','#7c3aed','#22d3ee','#34d399','#fbbf24','#60a5fa','#f472b6'];
      const layer=document.createElement('div'); layer.className='confetti'; document.body.appendChild(layer);
      for(let i=0;i<120;i++){ const p=document.createElement('i');
        p.style.left=(Math.random()*100)+'%'; p.style.background=colors[i%colors.length];
        p.style.animationDelay=(Math.random()*2.2)+'s'; p.style.animationDuration=(3+Math.random()*2.5)+'s';
        if(Math.random()>0.5)p.style.borderRadius='50%'; layer.appendChild(p); }
      setTimeout(()=>layer.remove(),6500);
    }
  </script>
</body>
</html>
""".replace("LAUNCHER_PLACEHOLDER", _LAUNCHER).replace("LAUNCHER_JSON", __import__("json").dumps(_LAUNCHER))
