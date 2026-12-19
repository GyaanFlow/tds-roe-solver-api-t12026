DASHBOARD_HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>T3-2026 GA7 helper</title>
<style>
:root{color-scheme:dark}body{margin:0;background:#0a1020;color:#e9f0ff;font:15px system-ui,sans-serif;line-height:1.55}
main{max-width:980px;margin:auto;padding:36px 18px 60px}h1{font-size:clamp(26px,5vw,40px);margin:4px 0 8px}
.card{border:1px solid #273650;background:#121b2e;border-radius:14px;padding:16px;margin:12px 0}
input{width:100%;background:#0a1221;color:#e9f0ff;border:1px solid #314563;border-radius:8px;padding:10px;font:13px ui-monospace,monospace}
pre{background:#070c15;border:1px solid #273650;border-radius:8px;padding:10px;white-space:pre-wrap;word-break:break-word;font:12px ui-monospace,monospace;color:#c5f5e6;max-height:300px;overflow:auto}
.muted{color:#9aabc4;font-size:13px}a{color:#7ab8ff}
</style></head><body><main>
<h1>GA7 helper</h1>
<p class="muted">Computed answers (diamonds, Juice Shop flags, JWT triage, CVSS, git secret, MCP audit) and ready-to-deploy files for the Cloudflare / Hugging Face questions. Nothing is stored.</p>
<div class="card"><label><b>Exam email</b></label><input id="email" type="email" placeholder="you@ds.study.iitm.ac.in"></div>
<div id="out"></div>
<script>
const $=s=>document.querySelector(s), root=()=>location.pathname.replace(/\/$/,'');
async function load(){const e=encodeURIComponent($('#email').value.trim().toLowerCase());if(!e.includes('%40'))return;
 const r=await fetch(`${root()}/${e}/answers`);const d=await r.json();$('#out').innerHTML='';
 for(const [q,v] of Object.entries(d)){const c=document.createElement('div');c.className='card';
  c.innerHTML=`<b>${q.toUpperCase()}</b> <span class="muted">${v.id||''}</span><pre></pre>`;c.querySelector('pre').textContent=v.answer??JSON.stringify(v,null,2);
  if(!v.answer){c.innerHTML+=`<p class="muted">Files: <a href="${root()}/${e}/answers/${q}">details</a></p>`}
  $('#out').appendChild(c)}}
$('#email').addEventListener('change',load);
</script></main></body></html>"""
