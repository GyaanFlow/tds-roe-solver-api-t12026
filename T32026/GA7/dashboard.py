DASHBOARD_HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>T3-2026 GA7 API Hub</title>
  <style>
    :root{color-scheme:dark;--bg:#0a1020;--panel:#121b2e;--line:#273650;--text:#e9f0ff;--muted:#9aabc4;--mint:#71e0c1;--blue:#7ab8ff;--red:#ff8585;--amber:#ffd37a}
    *{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px system-ui,sans-serif;line-height:1.55}
    main{max-width:1000px;margin:auto;padding:40px 18px 64px}h1{font-size:clamp(28px,5vw,44px);margin:6px 0 10px}
    .tag{color:var(--mint);font:12px ui-monospace,monospace;text-transform:uppercase;letter-spacing:.1em}
    .card{border:1px solid var(--line);background:var(--panel);border-radius:14px;padding:18px;margin:14px 0}
    .card h3{margin:2px 0 6px;font-size:17px}
    input{width:100%;background:#0a1221;color:var(--text);border:1px solid #314563;border-radius:8px;padding:10px;font:13px ui-monospace,monospace}
    button,a.btn{display:inline-block;background:#1c3c63;color:#eaf4ff;border:1px solid #35577f;border-radius:8px;padding:7px 12px;font:700 13px system-ui;cursor:pointer;text-decoration:none;margin:4px 6px 0 0}
    button:hover,a.btn:hover{background:#25507f}
    code,.url{font:12px ui-monospace,monospace;color:#b9d5ff;overflow-wrap:anywhere}.muted{color:var(--muted);font-size:13px}
    pre{background:#070c15;border:1px solid var(--line);border-radius:8px;padding:10px;white-space:pre-wrap;word-break:break-word;max-height:240px;overflow:auto;font:12px ui-monospace,monospace;color:#c5f5e6;margin:8px 0 0}
    .pill{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:1px 9px;font-size:11px;margin-left:6px;color:var(--muted)}
    .pill.live{color:var(--mint);border-color:#2b6b5a}.pill.files{color:var(--amber);border-color:#6b5a2b}.pill.manual{color:var(--blue);border-color:#2b4a6b}
    #status{font-size:13px}.ok{color:var(--mint)}.bad{color:var(--red)}
  </style>
</head>
<body><main>
  <div class="tag">T3 · 2026 · GA7</div><h1>GA7 service bench</h1>
  <p class="muted">Cloud deploys &amp; web security. Per-student answers (diamonds, Juice Shop flags, JWT triage, CVSS, git secret, MCP audit) and ready-to-deploy files for the Cloudflare / Hugging Face questions. Your email seeds everything exactly as the exam page does. Nothing is stored.</p>
  <div class="card">
    <label for="email"><b>Exam email</b></label>
    <input id="email" type="email" placeholder="you@ds.study.iitm.ac.in" autocomplete="email">
    <p id="status" class="muted">Checking the server…</p>
    <button onclick="loadAll()">Load all answers</button>
    <a class="btn" id="l-all" href="#" target="_blank" rel="noopener">Open JSON</a>
    <a class="btn" href="docs" target="_blank" rel="noopener">API reference</a>
  </div>
  <div id="cards"></div>
  <p class="muted">The hub cannot be the submitted URL for Q2, Q3, Q4 or Q7: the grader needs a hostname containing your word on workers.dev, pages.dev or hf.space. For those it generates the exact files. Never enter a Cloudflare, Hugging Face or Telegram token anywhere on this page.</p>
</main>
<script>
const Q=[
 {id:'q1',t:'Q1 · Average diamond price',kind:'live',d:'Mean price (rounded down) for your cut and colour. The page\u2019s \u201cchecking is locked\u201d gate is a browser-debugger exercise you do yourself.'},
 {id:'q2',t:'Q2 · Cloudflare Worker API',kind:'files',d:'worker.js + wrangler.jsonc with your code and operation. Deploy on your own Cloudflare account.',files:['worker.js','wrangler.jsonc'],fq:'q2'},
 {id:'q3',t:'Q3 · Cloudflare Pages page',kind:'files',d:'index.html with your tds-code meta tag.',files:['index.html'],fq:'q3'},
 {id:'q4',t:'Q4 · Hugging Face static + Gradio Spaces',kind:'files',d:'Static index.html, Gradio app.py (api_name calc) and requirements.txt.',files:['index.html','app.py','requirements.txt'],fq:'q4'},
 {id:'q5',t:'Q5 · Telegram bot',kind:'manual',d:'Your tag and an example username. Create the bot yourself with @BotFather.'},
 {id:'q6',t:'Q6 · Juice Shop flags',kind:'live',d:'CTF key, the three challenges and their flags (HMAC-SHA1 of the challenge name under the key).'},
 {id:'q7',t:'Q7 · Fixed notes API',kind:'files',d:'Fixed Worker (worker.js, wrangler.jsonc) or a Hugging Face Docker Space (app.py, Dockerfile, requirements.txt, README.md).',files:['worker.js','wrangler.jsonc'],fq:'q7',files2:['app.py','Dockerfile','requirements.txt','README.md'],fq2:'q7hf'},
 {id:'q8',t:'Q8 · Triage eight JWTs',kind:'live',d:'The reason for each token, in order.'},
 {id:'q9',t:'Q9 · CVSS 3.1 score',kind:'live',d:'Vector string, base score and rating.'},
 {id:'q10',t:'Q10 · Credential in Git history',kind:'live',d:'Commit hash, credential type and containment action.'},
 {id:'q11',t:'Q11 · MCP tool fingerprint audit',kind:'live',d:'Changed tool, its new required parameter and the current SHA-256.'}
];
const $=s=>document.querySelector(s), root=()=>location.pathname.replace(/\/$/,'');
const em=()=>encodeURIComponent($('#email').value.trim().toLowerCase());
const okEmail=()=>/^[^\s@\/]+@[^\s@\/]+\.[^\s@\/]+$/.test($('#email').value.trim());
const kindLabel={live:'paste answer',files:'deploy files',manual:'manual'};
const esc=s=>String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
function build(){
  $('#cards').innerHTML=Q.map(q=>`<div class="card" id="c-${q.id}"><h3>${q.t}<span class="pill ${q.kind}">${kindLabel[q.kind]}</span></h3>
    <div class="muted">${q.d}</div><div class="url" id="u-${q.id}"></div>
    <div><button onclick="show('${q.id}')">Show</button><button onclick="copyAns('${q.id}')">Copy answer</button>
    ${(q.files||[]).map(f=>`<a class="btn fl" data-q="${q.fq}" data-f="${f}" href="#" target="_blank" rel="noopener">${f}</a>`).join('')}
    ${(q.files2||[]).map(f=>`<a class="btn fl" data-q="${q.fq2}" data-f="${f}" href="#" target="_blank" rel="noopener">HF: ${f}</a>`).join('')}</div>
    <pre id="r-${q.id}" hidden></pre></div>`).join('');
}
function paint(){
  const e=em(), h=location.origin+root();
  $('#l-all').href=okEmail()?`${h}/${e}/answers`:'#';
  for(const q of Q){ $('#u-'+q.id).textContent=okEmail()?`${h}/${e}/answers/${q.id}`:'enter your email'; }
  document.querySelectorAll('a.fl').forEach(a=>{a.href=okEmail()?`${h}/${e}/files/${a.dataset.q}/${a.dataset.f}`:'#'});
  try{localStorage.setItem('t3ga7_email',$('#email').value.trim())}catch(_){}
}
async function get(id){
  if(!okEmail()) throw new Error('Enter a valid exam email first.');
  const r=await fetch(`${root()}/${em()}/answers/${id}`,{cache:'no-store'});
  if(!r.ok) throw new Error('HTTP '+r.status);
  return r.json();
}
function fmt(id,d){
  if(d.answer) return d.answer;
  const x={...d}; for(const k of ['worker_js','app_py','index_html','wrangler_jsonc','requirements_txt','hf_app_py','hf_dockerfile','hf_readme_md','hf_requirements_txt']) delete x[k];
  return JSON.stringify(x,null,2);
}
async function show(id){const p=$('#r-'+id);p.hidden=false;p.textContent='Loading…';
  try{p.textContent=fmt(id,await get(id))}catch(e){p.textContent=e.message}}
async function copyAns(id){try{const d=await get(id);await navigator.clipboard.writeText(d.answer||fmt(id,d));$('#status').textContent='Copied '+id.toUpperCase()+'.'}catch(e){$('#status').textContent=e.message}}
async function loadAll(){for(const q of Q) await show(q.id)}
async function wake(){
  const s=$('#status');
  for(let i=1;i<=6;i++){
    try{const r=await fetch(`${root()}/health`,{cache:'no-store'});const j=await r.json();
      if(r.ok&&j.status==='ok'){s.innerHTML='<span class="ok">Server awake.</span> Enter your email to see your answers.';return}}catch(_){}
    s.textContent=`Waking the free server (attempt ${i}/6)…`; await new Promise(r=>setTimeout(r,5000));
  }
  s.innerHTML='<span class="bad">Server did not respond.</span> Free hosts sleep when idle; reload in a minute.';
}
build();
try{$('#email').value=localStorage.getItem('t3ga7_email')||''}catch(_){}
$('#email').addEventListener('input',paint);paint();wake();
</script></body></html>"""
