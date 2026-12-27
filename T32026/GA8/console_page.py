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


_LANDING_HTML = """\
<!DOCTYPE html>
<html lang="en" data-bs-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>GA8 Console Solver</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      background: #0d1117; color: #c9d1d9; min-height: 100vh;
      display: flex; flex-direction: column; align-items: center;
      padding: 40px 20px;
    }
    .container { max-width: 700px; width: 100%; }
    h1 {
      font-size: 2rem; margin-bottom: 8px;
      background: linear-gradient(135deg, #e94560, #0f3460);
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .subtitle { color: #8b949e; margin-bottom: 32px; }
    .card {
      background: #161b22; border: 1px solid #30363d;
      border-radius: 12px; padding: 24px; margin-bottom: 20px;
    }
    .card h2 { font-size: 1.1rem; color: #e94560; margin-bottom: 12px; }
    .step { display: flex; gap: 12px; margin-bottom: 16px; }
    .step-num {
      flex-shrink: 0; width: 28px; height: 28px; border-radius: 50%;
      background: #0f3460; color: #fff; display: flex; align-items: center;
      justify-content: center; font-weight: bold; font-size: 14px;
    }
    .step-text { flex: 1; }
    .step-text a { color: #58a6ff; }
    code, pre {
      background: #0d1117; border: 1px solid #30363d; border-radius: 6px;
      padding: 2px 6px; font-size: 13px; color: #79c0ff;
    }
    pre {
      padding: 16px; overflow-x: auto; margin: 8px 0; cursor: pointer;
      position: relative; white-space: pre-wrap; word-break: break-all;
    }
    pre:hover::after {
      content: 'Click to copy'; position: absolute; top: 4px; right: 8px;
      font-size: 11px; color: #8b949e;
    }
    pre.copied::after { content: 'Copied!'; color: #4ade80; }
    .questions { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 12px; }
    .q {
      padding: 8px 12px; border-radius: 6px; font-size: 12px;
      border: 1px solid #30363d; background: #0d1117;
    }
    .q .w { color: #8b949e; float: right; }
    .solve { color: #4ade80; } .svc { color: #58a6ff; }
    .footer { margin-top: 32px; text-align: center; color: #484f58; font-size: 12px; }
    .warn {
      background: #1c1200; border: 1px solid #634800; border-radius: 8px;
      padding: 12px 16px; margin-bottom: 20px; font-size: 13px; color: #e3b341;
    }
  </style>
</head>
<body>
  <div class="container">
    <h1>GA8 Console Solver</h1>
    <p class="subtitle">Automated solver for TDS T3-2026 Graded Assignment 8</p>

    <div class="warn">
      <strong>⚠ Independent student tool.</strong> Not the official assignment.
      Review the solver code before pasting into your console.
    </div>

    <div class="card">
      <h2>How to use</h2>
      <div class="step">
        <div class="step-num">1</div>
        <div class="step-text">
          Open the assignment page:<br>
          <a href="https://exam.sanand.workers.dev/tds-2026-09-ga8" target="_blank" rel="noopener">
            https://exam.sanand.workers.dev/tds-2026-09-ga8
          </a><br>
          <small style="color:#8b949e">Make sure you're signed in with your exam email.</small>
        </div>
      </div>
      <div class="step">
        <div class="step-num">2</div>
        <div class="step-text">
          Open Developer Tools (F12 or Ctrl+Shift+I) → <strong>Console</strong> tab.
        </div>
      </div>
      <div class="step">
        <div class="step-num">3</div>
        <div class="step-text">
          Paste this launcher and press Enter:
          <pre id="launcher" onclick="copyLauncher(this)">fetch('SOLVER_URL/solver.js').then(r=>r.text()).then(eval)</pre>
          <small style="color:#8b949e">Or review the full <a href="/solver.js" target="_blank">solver.js</a> first.</small>
        </div>
      </div>
      <div class="step">
        <div class="step-num">4</div>
        <div class="step-text">
          A control panel appears. Click individual questions or <strong>Solve All</strong>.<br>
          Review the answers, then click <strong>Check</strong> and <strong>Save</strong>.
        </div>
      </div>
    </div>

    <div class="card">
      <h2>What it solves</h2>
      <div class="questions">
        <div class="q"><span class="solve">●</span> Q1 Burn Notice <span class="w">1m</span></div>
        <div class="q"><span class="solve">●</span> Q2 Phish Desk <span class="w">1m</span></div>
        <div class="q"><span class="solve">●</span> Q3 Deep Research <span class="w">1m</span></div>
        <div class="q"><span class="solve">●</span> Q4 Formaliser <span class="w">2m</span></div>
        <div class="q"><span class="solve">●</span> Q5 Spec Game <span class="w">2m</span></div>
        <div class="q"><span class="svc">●</span> Q6 Ledger <span class="w">2m</span></div>
        <div class="q"><span class="svc">●</span> Q7 Merkle <span class="w">2m</span></div>
        <div class="q"><span class="svc">●</span> Q8 Codebreaker <span class="w">2m</span></div>
        <div class="q"><span class="svc">●</span> Q9 Skill Quest <span class="w">2m</span></div>
        <div class="q"><span class="solve">●</span> Q10 Tiniest Brain <span class="w">2m</span></div>
      </div>
      <p style="margin-top:12px;font-size:12px;color:#8b949e">
        <span class="solve">●</span> = solved on exam page (same-origin) &nbsp;
        <span class="svc">●</span> = live API service
      </p>
    </div>

    <div class="card">
      <h2>Requirements</h2>
      <ul style="margin-left:16px;font-size:13px;line-height:1.8">
        <li>Q1-Q4, Q10: Just your quizSign (from the exam URL)</li>
        <li>Q5: AI Pipe token (from <a href="https://aipipe.org" target="_blank">aipipe.org</a>)</li>
        <li>Q6/Q7/Q8: Your attest_key (from exam page /questionData)</li>
        <li>Q9: Automatically sets SKILL.md URL from live API</li>
      </ul>
    </div>

    <div class="footer">
      GA8 Console Solver · Powered by
      <a href="https://23f1000805-tds-roe-solver-api-t12026.hf.space/t3ga8" style="color:#58a6ff">
        GA8 Live API
      </a>
    </div>
  </div>

  <script>
    // Fix launcher URL to this server
    const base = location.origin;
    document.getElementById('launcher').textContent =
      `fetch('${base}/solver.js').then(r=>r.text()).then(eval)`;

    function copyLauncher(el) {
      navigator.clipboard.writeText(el.textContent).then(() => {
        el.classList.add('copied');
        setTimeout(() => el.classList.remove('copied'), 1500);
      });
    }
  </script>
</body>
</html>
"""
