DASHBOARD_HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>T3-2026 GA8 API Hub</title>
  <style>
    :root{color-scheme:dark;--bg:#0a1020;--panel:#121b2e;--line:#273650;--text:#e9f0ff;--muted:#9aabc4;--mint:#71e0c1;--blue:#7ab8ff;--red:#ff8585;--amber:#ffd37a;--purple:#c5a3ff}
    *{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px system-ui,sans-serif;line-height:1.55}
    main{max-width:1000px;margin:auto;padding:40px 18px 64px}h1{font-size:clamp(28px,5vw,44px);margin:6px 0 10px}
    .tag{color:var(--mint);font:12px ui-monospace,monospace;text-transform:uppercase;letter-spacing:.1em}
    .card{border:1px solid var(--line);background:var(--panel);border-radius:14px;padding:18px;margin:14px 0}
    .card h3{margin:2px 0 6px;font-size:17px}
    input,textarea{width:100%;background:#0a1221;color:var(--text);border:1px solid #314563;border-radius:8px;padding:10px;font:13px ui-monospace,monospace}
    textarea{resize:vertical;min-height:60px}
    button,a.btn{display:inline-block;background:#1c3c63;color:#eaf4ff;border:1px solid #35577f;border-radius:8px;padding:7px 12px;font:700 13px system-ui;cursor:pointer;text-decoration:none;margin:4px 6px 0 0}
    button:hover,a.btn:hover{background:#25507f}
    button.danger{background:#5a1c1c;border-color:#7f3535}button.danger:hover{background:#7a2525}
    code,.url{font:12px ui-monospace,monospace;color:#b9d5ff;overflow-wrap:anywhere}.muted{color:var(--muted);font-size:13px}
    pre{background:#070c15;border:1px solid var(--line);border-radius:8px;padding:10px;white-space:pre-wrap;word-break:break-word;max-height:240px;overflow:auto;font:12px ui-monospace,monospace;color:#c5f5e6;margin:8px 0 0}
    .pill{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:1px 9px;font-size:11px;margin-left:6px;color:var(--muted)}
    .pill.svc{color:var(--mint);border-color:#2b6b5a}.pill.solve{color:var(--amber);border-color:#6b5a2b}
    .pill.guide{color:var(--purple);border-color:#5a2b6b}.pill.files{color:var(--blue);border-color:#2b4a6b}
    #status{font-size:13px}.ok{color:var(--mint)}.bad{color:var(--red)}
    .row{display:flex;gap:8px;flex-wrap:wrap;align-items:start}
    .hidden{display:none}
    details{margin:8px 0}details summary{cursor:pointer;color:var(--blue)}
  </style>
</head>
<body><main>
  <div class="tag">T3 &middot; 2026 &middot; GA8</div><h1>GA8 service bench</h1>
  <p class="muted">Server-based challenges. Hosted services for Q6/Q7/Q8/Q9 (grader tests these directly), automated solvers for Q1-Q5 &amp; Q10, and deploy-code generators. Set your email and attest key, then use the services.</p>

  <div class="card">
    <label for="email"><b>Exam email</b></label>
    <input id="email" type="email" placeholder="you@ds.study.iitm.ac.in" autocomplete="email">
    <div style="margin-top:10px">
      <label for="attest"><b>Attest key</b> <span class="muted">(from the exam page, same for Q6/Q7/Q8)</span></label>
      <input id="attest" type="text" placeholder="Paste your attest_key from /questionData">
    </div>
    <div style="margin-top:10px">
      <button onclick="saveConfig()">Save config</button>
      <button onclick="checkHealth()">Check health</button>
      <a class="btn" href="docs" target="_blank" rel="noopener">API reference</a>
    </div>
    <p id="status" class="muted">Checking the server&hellip;</p>
  </div>

  <div id="cards"></div>

  <p class="muted">For Q6/Q7/Q8 hosted services: set your attest key above, then submit the service URL to the exam. For Q9: submit the SKILL.md URL. For Q1-Q5 &amp; Q10: paste your quizSign to run the solver. Q5 also needs an AI Pipe token.</p>
</main>
<script>
const BASE = location.pathname.replace(/\/+$/, '');
const Q = [
  {id:'q1', t:'Q1 \u00b7 Burn Notice', kind:'solve', w:1,
   d:'Chain three bugs (IDOR \u2192 access control \u2192 SSRF) to find the flag. Automated solver walks the chain.'},
  {id:'q2', t:'Q2 \u00b7 Phish Desk', kind:'solve', w:1,
   d:'Classify phishing emails. Automated heuristic classifier with manual review option.'},
  {id:'q3', t:'Q3 \u00b7 Deep Research', kind:'solve', w:1,
   d:'Walk the memo chain within the read budget. Automated chain walker.'},
  {id:'q4', t:'Q4 \u00b7 Formaliser\'s Gauntlet', kind:'solve', w:2,
   d:'Fetches your brief, generates a MiniZinc constraint model. Run the solver yourself.'},
  {id:'q5', t:'Q5 \u00b7 Specification Game', kind:'solve', w:2,
   d:'Automated client interviewer. Needs quizSign + AI Pipe token (from aipipe.org).'},
  {id:'q6', t:'Q6 \u00b7 Durable Ledger', kind:'svc', w:2,
   d:'Exactly-once idempotent ledger. The grader POSTs /apply and GETs /state.'},
  {id:'q7', t:'Q7 \u00b7 Merkle Vault', kind:'svc', w:2,
   d:'RFC 6962 Merkle tree with /reset, /append, /proof. Grader verifies hashes independently.'},
  {id:'q8', t:'Q8 \u00b7 Codebreaker', kind:'svc', w:2,
   d:'Bulls & Cows minimax solver. POST /guess returns the optimal next guess.'},
  {id:'q9', t:'Q9 \u00b7 Skill Quest', kind:'svc', w:2,
   d:'Hosts a SKILL.md at a public URL. Submit the URL to the exam. Also provides transcript search API.'},
  {id:'q10', t:'Q10 \u00b7 Tiniest Brain', kind:'solve', w:2,
   d:'Fetches your 10 characters, provides optimised training script and model tips.'}
];

function el(id){return document.getElementById(id)}
function saved(k,v){if(v!==undefined)localStorage.setItem('ga8_'+k,v);return localStorage.getItem('ga8_'+k)||''}
function api(path,opts){return fetch(BASE+path,opts).then(r=>r.json())}

// restore
el('email').value = saved('email');
el('attest').value = saved('attest');

async function checkHealth(){
  el('status').className='muted'; el('status').textContent='Checking\u2026';
  try{
    const h=await api('/health');
    el('status').innerHTML='<span class="ok">\u2713 Online</span> &mdash; '+h.questions.length+' questions';
  }catch(e){el('status').innerHTML='<span class="bad">\u2717 Offline</span> '+e.message}
}
checkHealth();

async function saveConfig(){
  const em=el('email').value.trim().toLowerCase();
  const ak=el('attest').value.trim();
  if(!em){el('status').innerHTML='<span class="bad">Enter your email first</span>';return}
  saved('email',em); saved('attest',ak);
  if(ak){
    try{
      const r=await api('/'+encodeURIComponent(em)+'/config',{method:'POST',
        headers:{'Content-Type':'application/json'},body:JSON.stringify({attest_key:ak})});
      el('status').innerHTML=r.ok?'<span class="ok">\u2713 Config saved, attest key set</span>':
        '<span class="bad">'+r.error+'</span>';
    }catch(e){el('status').innerHTML='<span class="bad">Config save failed: '+e.message+'</span>'}
  } else {
    el('status').innerHTML='<span class="ok">\u2713 Email saved</span> (no attest key set)';
  }
  renderCards();
}

function svcUrl(qid){
  const em=saved('email');
  if(!em) return '(set email first)';
  const origin=location.origin;
  return origin+BASE+'/'+encodeURIComponent(em)+'/svc/'+qid;
}

function renderCards(){
  const em=saved('email');
  let html='';
  for(const q of Q){
    const pill=q.kind==='svc'?'svc':q.kind==='solve'?'solve':q.kind==='files'?'files':'guide';
    html+=`<div class="card" id="card-${q.id}">
      <h3>${q.t} <span class="pill ${pill}">${q.kind} \u00b7 ${q.w}m</span></h3>
      <p class="muted">${q.d}</p>`;

    if(q.kind==='svc'){
      if(q.id==='q9'){
        // Q9: show skill URL
        const skillUrl=em?location.origin+BASE+'/'+encodeURIComponent(em)+'/skill':'(set email first)';
        html+=`<div class="muted" style="margin:6px 0">SKILL.md URL to submit:</div>
          <code class="url">${skillUrl}</code>
          <div style="margin-top:8px">
            <button onclick="copyText('${skillUrl}')">Copy URL</button>
            <button onclick="testSkill()">Preview SKILL.md</button>
          </div>
          <p class="muted" style="margin-top:8px">Submit this URL to the exam. The grader fetches it and runs the agent. Upload transcript data via POST /q9/index to improve search results.</p>`;
      } else {
        const url=svcUrl(q.id);
        html+=`<div class="muted" style="margin:6px 0">Service URL to submit:</div>
          <code class="url">${url}</code>
          <div style="margin-top:8px">
            <button onclick="copyText('${url}')">Copy URL</button>
            <button onclick="testSvc('${q.id}')">Test /attest</button>
          </div>`;
        if(q.id==='q6'||q.id==='q7'||q.id==='q8'){
          html+=`<details><summary>Get standalone deploy code</summary>
            <div style="margin-top:6px">
              <button onclick="getCode('${q.id}')">Generate code</button>
              <pre id="code-${q.id}" class="hidden"></pre>
            </div></details>`;
        }
      }
    } else if(q.kind==='solve'){
      html+=`<div style="margin-top:8px">
        <label class="muted">quizSign (from exam page URL):</label>
        <textarea id="qs-${q.id}" rows="2" placeholder="Paste your quizSign here">${saved('qs_'+q.id)}</textarea>`;
      if(q.id==='q5'){
        html+=`<label class="muted" style="margin-top:6px;display:block">AI Pipe token (from aipipe.org):</label>
          <input id="aitoken" type="password" placeholder="Paste your AI Pipe token" value="${saved('aitoken')}">`;
      }
      html+=`<button onclick="runSolver('${q.id}')">Run solver</button>
      </div>`;
    }

    html+=`<pre id="out-${q.id}" class="hidden"></pre></div>`;
  }
  el('cards').innerHTML=html;
}
renderCards();

async function copyText(text){
  try{await navigator.clipboard.writeText(text)}catch{prompt('Copy:',text)}
}

async function testSvc(qid){
  const em=saved('email');
  if(!em){show(qid,'Set your email first');return}
  show(qid,'Testing attest endpoint\u2026');
  try{
    const url=`/${encodeURIComponent(em)}/svc/${qid}/attest?nonce=test123`;
    const r=await api(url);
    show(qid,JSON.stringify(r,null,2));
  }catch(e){show(qid,'Error: '+e.message)}
}

async function runSolver(qid){
  const em=saved('email');
  if(!em){show(qid,'Set your email first');return}
  const qs=el('qs-'+qid)?.value?.trim()||'';
  if(!qs){show(qid,'Paste your quizSign from the exam page URL');return}
  saved('qs_'+qid,qs);
  const payload={quizSign:qs};
  if(qid==='q5'){
    const tok=el('aitoken')?.value?.trim()||'';
    if(tok){saved('aitoken',tok);payload.aiPipeToken=tok}
  }
  show(qid,'Running solver\u2026 this may take 10\u201330 seconds');
  try{
    const r=await api('/'+encodeURIComponent(em)+'/solve/'+qid,{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload)});
    show(qid,JSON.stringify(r,null,2));
  }catch(e){show(qid,'Solver error: '+e.message)}
}

async function testSkill(){
  const em=saved('email');
  if(!em){show('q9','Set your email first');return}
  show('q9','Fetching SKILL.md\u2026');
  try{
    const r=await fetch(BASE+'/'+encodeURIComponent(em)+'/skill');
    show('q9',await r.text());
  }catch(e){show('q9','Error: '+e.message)}
}

async function getCode(qid){
  const em=saved('email');
  if(!em){show(qid,'Set your email first');return}
  try{
    const r=await api('/'+encodeURIComponent(em)+'/code/'+qid);
    const pre=el('code-'+qid);
    pre.textContent=JSON.stringify(r,null,2);
    pre.classList.remove('hidden');
  }catch(e){show(qid,'Error: '+e.message)}
}

function show(qid,text){
  const pre=el('out-'+qid);
  if(pre){pre.textContent=text;pre.classList.remove('hidden')}
}
</script>
</body></html>"""
