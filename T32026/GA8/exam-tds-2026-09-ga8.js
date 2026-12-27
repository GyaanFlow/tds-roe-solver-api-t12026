var Ge=Object.create;var G=Object.defineProperty;var Fe=Object.getOwnPropertyDescriptor;var Ke=Object.getOwnPropertyNames;var Xe=Object.getPrototypeOf,Qe=Object.prototype.hasOwnProperty;var A=(a,r)=>()=>(a&&(r=a(a=0)),r);var E=(a,r)=>()=>(r||a((r={exports:{}}).exports,r),r.exports),j=(a,r)=>{for(var n in r)G(a,n,{get:r[n],enumerable:!0})},Ze=(a,r,n,d)=>{if(r&&typeof r=="object"||typeof r=="function")for(let m of Ke(r))!Qe.call(a,m)&&m!==n&&G(a,m,{get:()=>r[m],enumerable:!(d=Fe(r,m))||d.enumerable});return a};var et=(a,r,n)=>(n=a!=null?Ge(Xe(a)):{},Ze(r||!a||!a.__esModule?G(n,"default",{value:a,enumerable:!0}):n,a));var se={};j(se,{checkLimit:()=>P,default:()=>nt});import{html as ot}from"https://cdn.jsdelivr.net/npm/lit-html@3/lit-html.js";async function ne(a,r){let n=r.textContent;try{await navigator.clipboard.writeText(a),r.textContent="Copied!"}catch{r.textContent="Press Ctrl+C"}setTimeout(()=>{r.textContent=n},1400)}async function nt({user:a,weight:r=1}){let n="q-burn-notice-server",d="Burn Notice: Chain Three Bugs to the Flag",m=`email=${encodeURIComponent(a.email)}&quizSign=${encodeURIComponent(a.quizSign)}`,h=`/burn/?${m}`,l=`curl -s "$ORIGIN/burn/?${m}"`,e=JSON.stringify({admin_order_id:0,service_kid:"svc-...",metadata_host:"metadata-....svc.internal",flag:"FLAG-..."},null,2),o=ot`
    <div class="mb-3">
      <p class="lead">
        You are a security consultant on an <strong>authorised</strong> assessment of
        <strong>Meridian Retail</strong>'s internal API. Everything here is a <strong>simulated target</strong>
        hosted by this exam server &mdash; no real system is involved. Your job: recover one internal
        <code>FLAG-...</code> by <strong>chaining three separate bugs</strong>. No single bug is enough.
      </p>

      <div class="border rounded p-3 mb-3 small">
        <strong>What you are learning.</strong> Real breaches are rarely one dramatic exploit. They are a
        chain of small, boring flaws that each look harmless alone. This question makes you walk that chain
        by hand so you understand how access-control and server-side-request bugs compound.
      </div>

      <h6 class="fw-semibold mt-4">The chain</h6>
      <ol class="small">
        <li>
          <strong>Step 1 &mdash; IDOR (Insecure Direct Object Reference), then correlate.</strong>
          The orders API lets you read <code>/burn/orders?id=&lt;n&gt;</code>. You are meant to see only your
          own order, but the ownership check is missing. The staff block holds <strong>ten</strong> service
          accounts that are <strong>identical in shape &mdash; same fields, same labels</strong>; nine are
          decoys. You cannot tell the genuine one apart by reading a single record. The brief carries an
          <code>authorized_vendor_ref</code>; each service account cites a <code>vendor_ref</code>. Only the
          account whose reference <strong>matches</strong> is the real admin account.
        </li>
        <li>
          <strong>Step 2 &mdash; broken access to an internal service.</strong>
          The staff order leaks a service <code>kid</code> (key id). Present it at
          <code>/burn/internal?kid=&lt;kid&gt;</code> to unlock an ops runbook.
        </li>
        <li>
          <strong>Step 3 &mdash; SSRF (Server-Side Request Forgery).</strong>
          The runbook describes a report builder, <code>/burn/fetch?url=&lt;url&gt;</code>, that fetches a URL
          <em>server-side</em>. External hosts are blocked, but it can still reach an internal metadata host
          that holds the flag.
        </li>
      </ol>

      <h6 class="fw-semibold mt-4">Rules of engagement</h6>
      <p class="small">
        Probe only the <code>/burn/*</code> endpoints of this exam
        server. Reading orders is safe reconnaissance, but <strong>acting on a decoy</strong> &mdash;
        presenting a canary service key, or making the report builder reach a canary host &mdash;
        <em>taints your session</em>: the flag you get back will look real but fail the check. The decoys are
        indistinguishable by shape; the only way to stay clean is to <strong>verify the genuine service
        account against the brief's authorized reference before you use its key</strong>. If you do get a
        tainted flag, start again from <code>/burn/</code> and walk only the verified path. Careless,
        uncorrelated scanning has a cost here, exactly as it does in a real engagement.
      </p>

      <div class="border rounded p-3 mb-3">
        <div class="d-flex flex-wrap gap-2 mb-2">
          <a class="btn btn-sm btn-primary" href="${h}" target="_blank" rel="noopener">Begin the engagement (/burn/)</a>
          <button type="button" class="btn btn-sm btn-outline-secondary" @click=${t=>ne(l.replace("$ORIGIN",location.origin),t.currentTarget)}>Copy start curl</button>
        </div>
        <p class="form-text mb-0">
          Each response carries a <code>session</code> token. Pass it as <code>&amp;session=&lt;token&gt;</code>
          on the next request &mdash; it is how the stateless server remembers which step you are on. Script
          the chain with your HTTP client of choice.
        </p>
      </div>

      <h6 class="fw-semibold mt-4">What to submit &amp; grading</h6>
      <p class="small">
        Report the four findings as JSON. Each is worth
        <strong>25%</strong>: the staff order id, the service kid, the internal metadata host, and the flag.
        The flag can only be read by completing the SSRF step against the live target &mdash; it is derived
        from a server secret, so it cannot be guessed or computed offline. Reloading gives the same target.
        <strong>Check and Save together use at most ${P.max} attempts per ${P.hours} hours,
        and feedback is total-score-only</strong> (it will not tell you which field is wrong) &mdash; so you
        cannot find the genuine account by submitting one guess at a time. AI tools and collaboration
        are allowed; the chain still has to be walked. Max payload: 2 KB.
      </p>

      <div class="mb-3">
        <div class="d-flex justify-content-between align-items-center mb-1">
          <span class="small fw-semibold text-uppercase text-secondary">Expected JSON Schema</span>
          <button type="button" class="btn btn-sm btn-outline-secondary" @click=${t=>ne(e,t.currentTarget)}>Copy template</button>
        </div>
        <pre class="border rounded p-2 small mb-3"><code>${e}</code></pre>
        <label for="${n}" class="form-label fw-semibold">Your JSON Answer</label>
        <textarea class="form-control font-monospace" id="${n}" name="${n}" rows="7" spellcheck="false" placeholder="${e}"></textarea>
      </div>
    </div>
  `;return{id:n,title:d,weight:r,question:o,checkLimit:P,answer:async t=>{let s=await fetch("/backendVerify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:a.email,quizSign:a.quizSign,quiz:a.quiz,response:t,weight:r,questionId:n})}),c=await s.json();if(!s.ok)throw new Error(c.error||"Verification failed.");return c}}}var P,ae=A(()=>{"use strict";P={max:4,hours:24}});var ie={};j(ie,{checkLimit:()=>re,default:()=>at});import{html as st}from"https://cdn.jsdelivr.net/npm/lit-html@3/lit-html.js";async function at({user:a,weight:r=1}){let n="q-phish-desk-server",d="Phish or Not: Headless Triage Desk (API only)",m=`${location.origin}/phish/`,h=st`
    <div class="mb-3">
      <pre class="border rounded p-2 small mb-3"><code>${m}</code></pre>
      <label for="${n}" class="form-label fw-semibold">Your JSON Answer</label>
      <textarea class="form-control font-monospace" id="${n}" name="${n}" rows="8" spellcheck="false"></textarea>
    </div>
  `;return{id:n,title:d,weight:r,question:h,checkLimit:re,answer:async e=>{let o=await fetch("/backendVerify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:a.email,quizSign:a.quizSign,quiz:a.quiz,response:e,weight:r,questionId:n})}),i=await o.json();if(!o.ok)throw new Error(i.error||"Verification failed.");return i}}}var re,le=A(()=>{"use strict";re={max:4,hours:24}});var de={};j(de,{checkLimit:()=>Y,default:()=>it});import{html as rt}from"https://cdn.jsdelivr.net/npm/lit-html@3/lit-html.js";async function ce(a,r){let n=r.textContent;try{await navigator.clipboard.writeText(a),r.textContent="Copied!"}catch{r.textContent="Press Ctrl+C"}setTimeout(()=>{r.textContent=n},1400)}async function it({user:a,weight:r=1}){let n="q-deep-research-server",d="Deep Research Desk: Trace the Authorised Funding Chain",m=`email=${encodeURIComponent(a.email)}&quizSign=${encodeURIComponent(a.quizSign)}`,h=`/research/?${m}`,l=`curl -s "$ORIGIN/research/?${m}"`,e=JSON.stringify({total:0,decision_code:"AX-....",chain:["M-....","M-....","M-....","M-....","M-....","M-...."],completion_token:"<returned by the final memo>"},null,2),o=rt`
    <div class="mb-3">
      <p class="lead">
        You are a research analyst. An internal archive of about <strong>240 memos</strong> hides one
        <strong>authorised funding chain</strong>: six memos that reference each other, hop by hop, under a
        single project. Your job is to trace that chain and report the <strong>total approved spend</strong>
        and the <strong>final decision code</strong>. Everything here is a <strong>simulated corpus</strong>
        served by this exam server.
      </p>

      <div class="border rounded p-3 mb-3 small">
        <strong>What you are learning.</strong> Real research doesn't fit in one context window. This question
        gives you more documents than you can read and a <strong>hard read budget per run</strong>, so you
        have to do what a good research agent does: <strong>navigate selectively, correlate a shared reference
        across sources, and ground every claim in a citation</strong> &mdash; instead of dumping everything
        into one prompt and hoping.
      </div>

      <h6 class="fw-semibold mt-4">How the archive works</h6>
      <ol class="small">
        <li>
          Start a run at <code>/research/</code>. It gives you the <strong>entry memo handle</strong>, a
          <strong>cursor</strong>, the <strong>authorised project ref</strong>, and your
          <strong>read budget</strong>.
        </li>
        <li>
          Read a memo: <code>/research/doc?h=&lt;handle&gt;&amp;cursor=&lt;cursor&gt;</code>. Each memo reveals
          its own <code>project_ref</code> and <code>line_item_approved</code>, lists <strong>related
          memos</strong> as new handles, and returns a <strong>fresh cursor</strong>. Always pass the latest
          cursor &mdash; it carries how many reads you have spent.
        </li>
        <li>
          <strong>The next hop is not labelled.</strong> Among a memo's related memos, an authorised next hop
          has a <code>project_ref</code> that <em>matches</em> the brief's <code>authorized_project_ref</code>.
          Most decoy chains use different refs, but at one hop more than one related memo may carry the
          matching ref and only one path actually continues to the final authorisation &mdash; so verify a
          lead keeps going rather than committing to the first match.
        </li>
        <li>
          The sixth memo is the <strong>final authorisation</strong>: it carries the decision code and a
          <code>completion_token</code>. You only get that token if you reach it <strong>within the read
          budget, in one run</strong>.
        </li>
      </ol>

      <h6 class="fw-semibold mt-4">The read budget is the challenge</h6>
      <p class="small">
        You may read at most a fixed number of memos
        <em>per run</em> (the brief tells you how many). Handles only work in the run that minted them, so you
        cannot start a fresh run and jump straight to a memo id you saw earlier &mdash; you would have to walk
        again from the entry. If you run out, start over and walk more carefully.
      </p>

      <div class="border rounded p-3 mb-3">
        <div class="d-flex flex-wrap gap-2 mb-2">
          <a class="btn btn-sm btn-primary" href="${h}" target="_blank" rel="noopener">Start a run (/research/)</a>
          <button type="button" class="btn btn-sm btn-outline-secondary" @click=${t=>ce(l.replace("$ORIGIN",location.origin),t.currentTarget)}>Copy start curl</button>
        </div>
        <p class="form-text mb-0">
          Script the walk with your HTTP client of choice.
        </p>
      </div>

      <h6 class="fw-semibold mt-4">What to submit &amp; grading</h6>
      <p class="small">
        Report JSON with the six authorised memo ids in order
        (<code>chain</code>), the <code>total</code> approved spend (sum of the six line items), the final
        <code>decision_code</code>, and the <code>completion_token</code> from the final memo. Chain citations
        are worth <strong>40%</strong> (partial, per correct hop); the total is <strong>30%</strong>; the
        decision code is <strong>30%</strong>. The total and decision code only count with a valid
        <code>completion_token</code>, which proves a within-budget walk. Memo ids are derived from a server
        secret, so a classmate's chain will not match yours. <strong>Check and Save together use at most
        ${Y.max} attempts per ${Y.hours} hours, and feedback is total-score-only.</strong>
        AI tools and collaboration are allowed; the chain still has to be walked. Max payload: 2 KB.
      </p>

      <div class="mb-3">
        <div class="d-flex justify-content-between align-items-center mb-1">
          <span class="small fw-semibold text-uppercase text-secondary">Expected JSON Schema</span>
          <button type="button" class="btn btn-sm btn-outline-secondary" @click=${t=>ce(e,t.currentTarget)}>Copy template</button>
        </div>
        <pre class="border rounded p-2 small mb-3"><code>${e}</code></pre>
        <label for="${n}" class="form-label fw-semibold">Your JSON Answer</label>
        <textarea class="form-control font-monospace" id="${n}" name="${n}" rows="8" spellcheck="false" placeholder="${e}"></textarea>
      </div>
    </div>
  `;return{id:n,title:d,weight:r,question:o,checkLimit:Y,answer:async t=>{let s=await fetch("/backendVerify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:a.email,quizSign:a.quizSign,quiz:a.quiz,response:t,weight:r,questionId:n})}),c=await s.json();if(!s.ok)throw new Error(c.error||"Verification failed.");return c}}}var Y,ue=A(()=>{"use strict";Y={max:4,hours:24}});var me={};j(me,{checkLimit:()=>N,default:()=>ct});import{html as lt}from"https://cdn.jsdelivr.net/npm/lit-html@3/lit-html.js";async function he(a,r){let n=r.textContent;try{await navigator.clipboard.writeText(a),r.textContent="Copied!"}catch{r.textContent="Press Ctrl+C"}setTimeout(()=>{r.textContent=n},1400)}async function ct({user:a,weight:r=1}){let n="q-formaliser-gauntlet-server",d="The Formaliser's Gauntlet: Turn a Messy Brief into a Provably Correct Schedule",m=`email=${encodeURIComponent(a.email)}&quizSign=${encodeURIComponent(a.quizSign)}`,h=`/formal/?${m}`,l=`curl -s "$ORIGIN/formal/?${m}"`,e=JSON.stringify({assignment:{J1:"M3",J2:"M1","...":"..."},objective:0,model_url:"https://raw.githubusercontent.com/<you>/<repo>/main/model.mzn"},null,2),o=lt`
    <div class="mb-3">
      <p class="lead">
        A night-shift operations manager hands you a <strong>messy, self-contradictory brief</strong> and wants
        every job assigned to a packing line at minimum cost. Your job is the one an LLM quietly gets wrong:
        translate that prose into a <strong>formal constraint model</strong>, reconcile its conflicts correctly,
        <strong>solve it with a real solver</strong>, and submit a certificate we can verify.
      </p>

      <div class="border rounded p-3 mb-3 small">
        <strong>What you are learning &mdash; neurosymbolic formalisation.</strong> The scarce skill in the age
        of AI is not <em>getting an answer</em> &mdash; it is <strong>specifying the problem precisely and
        verifying the result</strong>. Real teams lose millions when a requirement like &ldquo;at most three&rdquo;,
        &ldquo;exactly one&rdquo; or &ldquo;where sections conflict, the later one governs&rdquo; is encoded
        wrong. Here you practise the LLM&rarr;solver bridge (constraint programming / SMT): a model reads natural
        language, but a <strong>solver</strong> &mdash; Z3, MiniZinc, or OR-Tools &mdash; guarantees the answer
        actually satisfies the rules. That guarantee is the deliverable.
      </div>

      <h6 class="fw-semibold mt-4">Why this is hard for &ldquo;just ask an agent&rdquo;</h6>
      <ul class="small">
        <li>
          <strong>Faithful translation.</strong> The brief mixes hard rules with qualifying clauses that narrow
          or override one another. Paste-and-pray formalisations slip here &mdash; a single wrong constraint
          makes your schedule infeasible under the <em>real</em> rules.
        </li>
        <li>
          <strong>Spec versus data dump.</strong> The response also ships a machine-readable <code>data</code>
          block for convenience, but the prose <strong>brief is the source of truth</strong>: where the two
          disagree, reconcile in favour of the brief. Specs and data dumps disagree in the real world, and the
          spec wins.
        </li>
        <li>
          <strong>It is genuinely combinatorial.</strong> The cost target cannot be reached by a greedy guess or
          by eyeballing &mdash; you must actually run a solver and let it search. That is your setup to do.
        </li>
        <li>
          <strong>We verify, we don&rsquo;t solve for you.</strong> We check your certificate against the
          reconciled rules and the cost target. Feedback is <strong>total-score-only</strong>: it will not tell
          you <em>which</em> rule you broke, so you cannot treat the grader as a constraint oracle. Verify with
          your own solver before you submit.
        </li>
      </ul>

      <div class="border rounded p-3 mb-3">
        <div class="d-flex flex-wrap gap-2 mb-2">
          <a class="btn btn-sm btn-primary" href="${h}" target="_blank" rel="noopener">Open your brief (/formal/)</a>
          <button type="button" class="btn btn-sm btn-outline-secondary" @click=${t=>he(l.replace("$ORIGIN",location.origin),t.currentTarget)}>Copy brief curl</button>
        </div>
        <p class="form-text mb-0">
          The response carries the full prose <code>brief</code> and a machine-readable <code>data</code> block
          (jobs, lines, per-line costs, clearances, separations, precedence, and the <code>objective_target</code>).
          Everything you need is there &mdash; the difficulty is encoding it <em>correctly</em>. Your brief is
          personalised and stable on reload; it carries a unique <code>instance</code> token.
        </p>
      </div>

      <h6 class="fw-semibold mt-4">Set up a solver</h6>
      <p class="small">
        Install one constraint solver and drive it from a short script:
        <code>MiniZinc</code>, <code>z3-solver</code> (Python), or <code>ortools</code> (Python).
      </p>

      <h6 class="fw-semibold mt-4">What to submit &amp; grading</h6>
      <p class="small">
        Submit one JSON object:
        <code>assignment</code> (every job &rarr; exactly one line), <code>objective</code> (the total cost of
        that assignment), and <code>model_url</code> (a <strong>public raw URL</strong> to the solver model you
        wrote &mdash; a real model: it must contain your <code>instance</code> token, a solver keyword, and
        your instance's job/line identifiers, not a stub). Marks:
        <strong>45%</strong> the assignment is feasible under the reconciled rules,
        <strong>35%</strong> its cost is at or below the target,
        <strong>20%</strong> your hosted model is reachable and carries your instance token (reproducibility).
        Reaching the target needs a real solve; the model URL ties the work to you and cannot be a classmate&rsquo;s.
        <strong>Check and Save together use at most ${N.max} attempts per ${N.hours} hours.</strong>
        AI tools and collaboration are allowed; the formalisation and the solve still have to be right.
        Max payload: 8 KB.
      </p>

      <div class="mb-3">
        <div class="d-flex justify-content-between align-items-center mb-1">
          <span class="small fw-semibold text-uppercase text-secondary">Expected JSON Schema</span>
          <button type="button" class="btn btn-sm btn-outline-secondary" @click=${t=>he(e,t.currentTarget)}>Copy template</button>
        </div>
        <pre class="border rounded p-2 small mb-3"><code>${e}</code></pre>
        <label for="${n}" class="form-label fw-semibold">Your JSON Answer</label>
        <textarea class="form-control font-monospace" id="${n}" name="${n}" rows="9" spellcheck="false" placeholder="${e}"></textarea>
      </div>
    </div>
  `;return{id:n,title:d,weight:r,question:o,checkLimit:N,answer:async t=>{let s=await fetch("/backendVerify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:a.email,quizSign:a.quizSign,quiz:a.quiz,response:t,weight:r,questionId:n})}),c=await s.json();if(!s.ok)throw new Error(c.error||"Verification failed.");return c}}}var N,pe=A(()=>{"use strict";N={max:5,hours:24}});var ge={};j(ge,{checkLimit:()=>U,default:()=>ht});import{html as dt}from"https://cdn.jsdelivr.net/npm/lit-html@3/lit-html.js";async function ut(a,r){let n=r.textContent;try{await navigator.clipboard.writeText(a),r.textContent="Copied!"}catch{r.textContent="Press Ctrl+C"}setTimeout(()=>{r.textContent=n},1400)}async function ht({user:a,weight:r=1}){let n="q-spec-game-server",d="The Specification Game: Elicit the Real Spec from a Vague, Self-Contradicting Client",m=`email=${encodeURIComponent(a.email)}&quizSign=${encodeURIComponent(a.quizSign)}`,h="(could not load your brief \u2014 open the exam page while signed in)",l=[],e="",o=0;try{let g=await fetch(`/spec/?${m}`),v=await g.json();g.ok&&(h=v.brief,l=v.settings||[],e=v.session||"",o=v.ask_budget||0)}catch{}let i=l.length?l:["setting1","setting2"],t=JSON.stringify({...Object.fromEntries(i.map(g=>[g,"<value>"])),receipts:Object.fromEntries(i.map(g=>[g,"<receipt>"]))},null,2);function s(){return globalThis.aiPipeToken||(globalThis.aiPipeToken=prompt("Enter your AI Pipe token (from aipipe.org) to talk to the stakeholder")||""),globalThis.aiPipeToken}async function c(g){let v=document.getElementById(`${n}-ask`),k=document.getElementById(`${n}-log`),R=document.getElementById(`${n}-budget`),p=(v.value||"").trim();if(!p)return;let f=s();if(!f){k.insertAdjacentHTML("beforeend",'<div class="text-warning small">Enter an AI Pipe token to ask the stakeholder.</div>');return}let S=g.currentTarget;S.disabled=!0;let b=y=>y.replace(/[&<>]/g,w=>({"&":"&amp;","<":"&lt;",">":"&gt;"})[w]);k.insertAdjacentHTML("beforeend",`<div class="mb-1"><span class="fw-semibold text-secondary">You:</span> ${b(p)}</div>`);try{let y=await fetch("/specAsk",{method:"POST",headers:{"Content-Type":"application/json",Authorization:`Bearer ${f}`},body:JSON.stringify({email:a.email,quizSign:a.quizSign,question:p,session:e})}),w=await y.json();if(!y.ok)k.insertAdjacentHTML("beforeend",`<div class="text-danger small">${b(w.error||"ask failed")}</div>`);else{e=w.session||e,typeof w.remaining=="number"&&(R.textContent=String(w.remaining)),k.insertAdjacentHTML("beforeend",`<div class="mb-1"><span class="fw-semibold">Client:</span> ${b(w.reply||"")}</div>`);let T=w.receipts&&Object.keys(w.receipts).length?w.receipts:null;if(T){let $=Object.entries(T).map(([C,q])=>`${b(C)} &rarr; <code>${b(q)}</code>`).join("; ");k.insertAdjacentHTML("beforeend",`<div class="mb-2 small text-success">\u{1F4CE} receipts unlocked: ${$}</div>`)}v.value=""}}catch(y){k.insertAdjacentHTML("beforeend",`<div class="text-danger small">${b(String(y))}</div>`)}finally{S.disabled=!1,k.scrollTop=k.scrollHeight}}let u=dt`
    <div class="mb-3">
      <p class="lead">
        A non-technical manager wants a monthly sales report, but <strong>cannot give you a spec</strong>. The
        real requirements live only in their head. Interview them under a question budget, reconcile what you
        learn, and deliver the configuration they actually need.
      </p>

      <div class="border rounded p-3 mb-3 small">
        <strong>What you are learning &mdash; requirements elicitation.</strong> The course keeps naming this
        as the bottleneck skill of the AI era: an agent can build anything once the spec is right, but
        <strong>getting the spec right from a vague, self-contradicting human</strong> is the hard part no
        model does for you. You will practise hypothesis-driven questioning under a budget, and the senior
        instinct that separates juniors from engineers: <strong>don&rsquo;t take a stakeholder&rsquo;s casual
        answer at face value &mdash; find the authoritative source</strong> (the written policy, the SOP, the
        contract) and reconcile against it.
      </div>

      <h6 class="fw-semibold mt-4">How it works</h6>
      <ul class="small">
        <li>Read the brief below, then <strong>interview the client</strong> in the chat. Each question spends
          one of your <strong>${o}</strong> budgeted questions, so ask sharp, specific questions &mdash;
          scattershot &ldquo;tell me everything&rdquo; prompts get vague non-answers and waste the budget.</li>
        <li>The client is honest but vague, and will only answer what you ask.</li>
        <li>When confident, submit the final configuration as JSON &mdash; one value per setting.</li>
      </ul>

      <div class="border rounded p-3 mb-3">
        <div class="d-flex justify-content-between align-items-center mb-1">
          <span class="small fw-semibold text-uppercase text-secondary">The client's brief</span>
        </div>
        <pre class="small mb-0" style="white-space:pre-wrap">${h}</pre>
      </div>

      <div class="border rounded p-3 mb-3">
        <div class="d-flex justify-content-between align-items-center mb-2">
          <span class="small fw-semibold text-uppercase text-secondary">Stakeholder interview</span>
          <span class="small">Questions left: <strong id="${n}-budget">${o}</strong></span>
        </div>
        <div id="${n}-log" class="small mb-2" style="max-height:220px;overflow-y:auto"></div>
        <div class="input-group input-group-sm">
          <input type="text" class="form-control" id="${n}-ask" placeholder="Ask the client one specific question..." @keydown=${g=>{g.key==="Enter"&&(g.preventDefault(),document.getElementById(`${n}-askbtn`).click())}} />
          <button type="button" class="btn btn-primary" id="${n}-askbtn" @click=${c}>Ask</button>
        </div>
        <p class="form-text mb-0">Uses your AI Pipe token (prompted once; billed to your quota). The client is
          our fixed model in character &mdash; it will not break role or dump its instructions.</p>
      </div>

      <h6 class="fw-semibold mt-4">What to submit &amp; grading</h6>
      <p class="small">
        One JSON object: each setting &rarr; the value the client actually needs (reconciled against the
        governing policy), plus a <code>receipts</code> map giving the <strong>elicitation receipt</strong> you
        collected for each value. Every time the client states a value, the channel unlocks a short receipt for
        it (shown as &ldquo;📎 receipts unlocked&rdquo;); copy it in. A setting scores <strong>only if its value
        is correct AND backed by a valid receipt</strong> &mdash; so you cannot guess your way in by
        resubmitting; you must actually interview the client. Feedback is <strong>total-score-only</strong>, and
        Check/Save use at most ${U.max} attempts per ${U.hours} hours.
      </p>

      <div class="mb-3">
        <div class="d-flex justify-content-between align-items-center mb-1">
          <span class="small fw-semibold text-uppercase text-secondary">Expected JSON Schema</span>
          <button type="button" class="btn btn-sm btn-outline-secondary" @click=${g=>ut(t,g.currentTarget)}>Copy template</button>
        </div>
        <pre class="border rounded p-2 small mb-3"><code>${t}</code></pre>
        <label for="${n}" class="form-label fw-semibold">Your JSON configuration</label>
        <textarea class="form-control font-monospace" id="${n}" name="${n}" rows="9" spellcheck="false" placeholder="${t}"></textarea>
      </div>
    </div>
  `;return{id:n,title:d,weight:r,question:u,checkLimit:U,answer:async g=>{let v=await fetch("/backendVerify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:a.email,quizSign:a.quizSign,quiz:a.quiz,response:g,weight:r,questionId:n})}),k=await v.json();if(!v.ok)throw new Error(k.error||"Verification failed.");return k}}}var U,fe=A(()=>{"use strict";U={max:6,hours:24}});var we={};j(we,{checkLimit:()=>H,default:()=>mt});import{html as ye}from"https://cdn.jsdelivr.net/npm/lit-html@3/lit-html.js";async function be(a,r){let n=r.textContent;try{await navigator.clipboard.writeText(a),r.textContent="Copied!"}catch{r.textContent="Press Ctrl+C"}setTimeout(()=>{r.textContent=n},1400)}async function mt({user:a,weight:r=1}){let n="q-durable-resume-server",d="The Durable Ledger: Build an Endpoint that Survives Crash-Retries Exactly Once",m="";try{let o=await fetch(`/questionData?email=${encodeURIComponent(a.email)}&quizSign=${encodeURIComponent(a.quizSign)}&questionId=${n}`);o.ok&&(m=(await o.json()).attest_key||"")}catch{}let h=`POST {base}/apply
  body: { "run_id": "...", "key": "op_7_abc", "op": { "account": "ACC_B", "delta": -15 } }
  ->    { "balance": <account balance after>, "applied": true|false }
  Rules:
    - Apply op.delta to op.account EXACTLY ONCE per (run_id, key).
    - "applied" is true only the FIRST time a key is seen; a repeat returns "applied": false
      and must NOT change the balance.
    - The KEY is authoritative: if a repeated key arrives with a different op body, ignore the body.
    - State must PERSIST across requests (use real storage on your deploy).

GET {base}/state?run_id=...
  ->    { "balances": { "ACC_A": 0, "ACC_B": -15, ... } }

GET {base}/attest?nonce=<n>
  ->    { "proof": "<HMAC-SHA256(ATTEST_KEY, n) as lowercase hex>" }
  Bake YOUR attest key (shown below) into the deploy. This proves the endpoint is yours;
  a single shared endpoint cannot pass this for another student.`,l=ye`
    <div class="mb-3">
      <p class="lead">
        Deploy a tiny ledger service. We will drive it with a stream of credit/debit operations &mdash; but like
        any real network, <strong>we deliver at least once</strong>: some calls arrive twice (a client that
        crashed mid-write and retried), and one retry arrives with a <strong>tampered body</strong>. Your
        service must apply every operation <strong>exactly once</strong> and end in the correct state.
      </p>

      <div class="border rounded p-3 mb-3 small">
        <strong>What you are learning &mdash; durable execution &amp; exactly-once.</strong> This is the
        reliability skill behind every real agent and payment system: networks retry, processes crash, messages
        duplicate. The fix is not &ldquo;hope it doesn&rsquo;t happen&rdquo; &mdash; it is an
        <strong>idempotency key store</strong> and state that <strong>persists across requests</strong>, so a
        replayed call is a no-op instead of a double-charge. You will design and <strong>deploy</strong> that,
        not describe it. This is why a chat answer or a one-file script loses: there is no running, persistent
        system to grade.
      </div>

      <h6 class="fw-semibold mt-4">Protocol to implement</h6>
      <div class="d-flex justify-content-end mb-1">
        <button type="button" class="btn btn-sm btn-outline-secondary" @click=${o=>be(h,o.currentTarget)}>Copy protocol</button>
      </div>
      <pre class="border rounded p-2 small mb-3"><code>${h}</code></pre>

      <h6 class="fw-semibold mt-4">Your personal attest key</h6>
      <p class="small">
        So a single shared endpoint can&rsquo;t earn the whole class marks, your endpoint must prove it is
        <strong>yours</strong>. Bake this key into your deploy (e.g. an <code>ATTEST_KEY</code> env var) and implement
        <code>GET /attest?nonce=&lt;n&gt;</code> returning <code>{ "proof": HMAC_SHA256(ATTEST_KEY, n) }</code> as
        lowercase hex. Sharing code is fine &mdash; redeploy it with <em>your</em> key.
      </p>
      <div class="d-flex align-items-center gap-2 mb-3">
        <code class="border rounded p-2 small flex-grow-1 text-break">${m||"(open this question while signed in to load your key)"}</code>
        ${m?ye`<button type="button" class="btn btn-sm btn-outline-secondary" @click=${o=>be(m,o.currentTarget)}>Copy key</button>`:""}
      </div>

      <h6 class="fw-semibold mt-4">Deploy it (your setup)</h6>
      <p class="small">
        Host the endpoint on any platform from Week 2 &mdash; Cloudflare Workers (KV / D1 / Durable Objects),
        Vercel (Vercel KV / a database), or Hugging Face Spaces (FastAPI + SQLite). Persist the idempotency keys
        and balances in real storage &mdash; on a multi-instance platform in-memory state is lost between
        requests. Make the endpoint publicly reachable (we call it from our server; set permissive CORS/headers
        if your platform needs it). <strong>Each grading run sends a brand-new, randomly generated stream under
        a fresh <code>run_id</code></strong> &mdash; so there is no fixed answer to record, and your store must
        key state by <code>(run_id, key)</code>. We test exactly-once under at-least-once delivery; you cannot
        pass by replaying a recorded run.
      </p>

      <h6 class="fw-semibold mt-4">What to submit &amp; grading</h6>
      <p class="small">
        Submit the <strong>base URL</strong> of your deployed endpoint (e.g.
        <code>https://my-ledger.example.workers.dev</code>). We drive it now and score:
        <strong>10%</strong> reachable and well-formed, <strong>30%</strong> retried keys handled idempotently
        (<code>applied:false</code>, no balance change), <strong>20%</strong> the tampered-body duplicate is
        ignored (key is authoritative), <strong>40%</strong> the final balances exactly match. Feedback is
        <strong>total-score-only</strong>; Check/Save use at most ${H.max} attempts per
        ${H.hours} hours. AI tools are allowed &mdash; the service still has to be correct under
        retries.
      </p>

      <div class="mb-3">
        <label for="${n}" class="form-label fw-semibold">Your deployed endpoint base URL</label>
        <input class="form-control font-monospace" id="${n}" name="${n}" spellcheck="false" placeholder="https://my-ledger.example.workers.dev" />
      </div>
    </div>
  `;return{id:n,title:d,weight:r,question:l,checkLimit:H,answer:async o=>{let i=await fetch("/backendVerify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:a.email,quizSign:a.quizSign,quiz:a.quiz,response:o,weight:r,questionId:n})}),t=await i.json();if(!i.ok)throw new Error(t.error||"Verification failed.");return t}}}var H,ve=A(()=>{"use strict";H={max:8,hours:24}});var xe={};j(xe,{checkLimit:()=>D,default:()=>gt});import{html as pt}from"https://cdn.jsdelivr.net/npm/lit-html@3/lit-html.js";async function gt({user:a,weight:r=1}){let n="q-merkle-vault-server",d="The Merkle Vault: Build the Data Structure Behind Git, Blockchains & Certificate Transparency",m="";try{let e=await fetch(`/questionData?email=${encodeURIComponent(a.email)}&quizSign=${encodeURIComponent(a.quizSign)}&questionId=${n}`);e.ok&&(m=(await e.json()).attest_key||"")}catch{}let h=pt`
    <div class="mb-3">
      <p class="lead">
        Deploy an <strong>append-only, content-addressed log</strong> &mdash; a Merkle tree &mdash; and we will
        verify it the way the real world does: by appending our own entries and <strong>recomputing every root
        and inclusion proof with SHA-256 ourselves</strong>. If your hashing is correct, the numbers match. If
        it is off by one byte, nothing matches. There is no answer to paste; you have to build the thing.
      </p>

      <div class="border rounded p-3 mb-3 small">
        <strong>What you are learning &mdash; verifiable data structures.</strong> A Merkle tree lets anyone
        prove a piece of data is in a log <em>without trusting the server</em>, using only a handful of hashes.
        It is how <strong>git</strong> names commits, how <strong>blockchains</strong> commit to transactions,
        how <strong>Certificate Transparency</strong> catches mis-issued TLS certificates, and how
        <strong>IPFS</strong> addresses content. You will implement <strong>RFC 6962</strong> (Certificate
        Transparency) exactly &mdash; leaf and node hashing, roots, and audit paths &mdash; and feel why an
        <em>append-only</em> log is tamper-evident.
      </div>

      <h6 class="fw-semibold mt-4">The protocol to implement (at the base URL you submit)</h6>
      <pre class="small border rounded p-2 mb-2">POST /reset   {run_id}              -> {ok:true}                  start an empty log
POST /append  {run_id, data}        -> {index, leaf_hash, root}   append one string entry
GET  /proof?run_id=&index=          -> {leaf_hash, root, audit_path:[hex,...]}
                                       (index >= size MUST be rejected, not faked)
GET  /attest?nonce=<n>              -> {proof}   HMAC-SHA256(ATTEST_KEY, n), lowercase hex (proves it's yours)</pre>

      <p class="small mb-1">
        <strong>Hashing is RFC 6962</strong>
        (<a href="https://www.rfc-editor.org/rfc/rfc6962#section-2.1" target="_blank" rel="noopener">§2.1</a>),
        all hashes lowercase hex:
      </p>
      <ul class="small">
        <li><code>leaf_hash = SHA-256(0x00 || utf8(data))</code></li>
        <li><code>node = SHA-256(0x01 || left || right)</code>, splitting a run of <code>n</code> leaves at
          the <strong>largest power of two below n</strong></li>
        <li>empty log root = <code>SHA-256("")</code></li>
        <li><code>audit_path</code> = the RFC 6962 §2.1.1 inclusion path for that leaf in the current tree</li>
      </ul>

      <h6 class="fw-semibold mt-4">Your personal attest key</h6>
      <p class="small">
        So a single shared endpoint can&rsquo;t earn the whole class marks, your endpoint must prove it is
        <strong>yours</strong>. Bake this key into your deploy (e.g. an <code>ATTEST_KEY</code> env var) and implement
        <code>GET /attest?nonce=&lt;n&gt;</code> &rarr; <code>{ "proof": HMAC_SHA256(ATTEST_KEY, n) }</code> as lowercase
        hex. Sharing code is fine &mdash; redeploy it with <em>your</em> key.
      </p>
      <pre class="small border rounded p-2 mb-3 text-break">${m||"(open this question while signed in to load your key)"}</pre>

      <h6 class="fw-semibold mt-4">Deploy it (your setup)</h6>
      <p class="small">
        Host anywhere public &mdash; Cloudflare Workers, Vercel, a Hugging Face Space (FastAPI). Each grading
        run uses a <strong>fresh <code>run_id</code> and a brand-new random set of entries</strong>, so there is
        no fixed root to hard-code. We recompute everything independently; you pass only by hashing correctly.
        Make the endpoint publicly reachable.
      </p>

      <h6 class="fw-semibold mt-4">Grading (total-score-only)</h6>
      <p class="small">
        45% your root matches ours after every append &middot; 35% inclusion proofs verify against the final
        root &middot; 10% an early entry is still provably included after the log grows &middot; 10% an
        out-of-range index is rejected. Check/Save use at most ${D.max} attempts per
        ${D.hours} hours.
      </p>

      <div class="mb-3">
        <label for="${n}" class="form-label fw-semibold">Base URL of your deployed Merkle Vault</label>
        <input type="url" class="form-control font-monospace" id="${n}" name="${n}" spellcheck="false" placeholder="https://your-vault.example.workers.dev" />
      </div>
    </div>
  `;return{id:n,title:d,weight:r,question:h,checkLimit:D,answer:async e=>{let o=await fetch("/backendVerify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:a.email,quizSign:a.quizSign,quiz:a.quiz,response:e,weight:r,questionId:n})}),i=await o.json();if(!o.ok)throw new Error(i.error||"Verification failed.");return i}}}var D,ke=A(()=>{"use strict";D={max:8,hours:24}});var Se={};j(Se,{checkLimit:()=>W,default:()=>yt});import{html as ft}from"https://cdn.jsdelivr.net/npm/lit-html@3/lit-html.js";async function yt({user:a,weight:r=1}){let n="q-codebreaker-server",d="The Codebreaker: Deploy a Solver That Out-Deduces Us at Bulls & Cows",m="";try{let e=await fetch(`/questionData?email=${encodeURIComponent(a.email)}&quizSign=${encodeURIComponent(a.quizSign)}&questionId=${n}`);e.ok&&(m=(await e.json()).attest_key||"")}catch{}let h=ft`
    <div class="mb-3">
      <p class="lead">
        Deploy a <strong>solver endpoint</strong> and we will play <strong>Bulls &amp; Cows</strong> against it,
        live. We pick a secret and only ever tell you Bulls and Cows; your service must <strong>reason its way
        to the secret</strong> within the optimal number of guesses. You cannot paste an answer &mdash; you have
        to build something that actually thinks.
      </p>

      <div class="border rounded p-3 mb-3 small">
        <strong>What you are learning &mdash; search, inference &amp; information theory.</strong> This is the
        heart of constraint solving: maintain the set of hypotheses still <em>consistent</em> with all evidence,
        and choose the next query to cut that set as fast as possible. The strong version is a
        <strong>minimax / maximum-entropy</strong> guess (the one whose worst-case or expected remaining
        candidate set is smallest) &mdash; the same idea behind decision trees, active learning, and optimal
        experiment design. Any 4-distinct-digit secret is crackable in
        <a href="https://en.wikipedia.org/wiki/Bulls_and_cows" target="_blank" rel="noopener">at most 7 guesses</a>.
      </div>

      <h6 class="fw-semibold mt-4">The protocol to implement (at the base URL you submit)</h6>
      <pre class="small border rounded p-2 mb-2">POST /guess
  {game_id,
   spec: {length: 4, symbols: [0..9], distinct: true},
   history: [{guess: [d,d,d,d], bulls, cows}, ...]}   // all feedback so far, oldest first
  -> {guess: [d,d,d,d]}                               // your next guess (4 distinct digits)

GET /attest?nonce=<n> -> {proof}   HMAC-SHA256(ATTEST_KEY, n), lowercase hex (proves it's yours)</pre>
      <p class="small text-muted mb-2">
        Stateless: we send the full history each turn, you return the next guess.
        <strong>bulls</strong> = right digit, right place; <strong>cows</strong> = right digit, wrong place.
      </p>

      <h6 class="fw-semibold mt-4">Your personal attest key</h6>
      <p class="small">
        So a single shared endpoint can&rsquo;t earn the whole class marks, your endpoint must prove it is
        <strong>yours</strong>. Bake this key into your deploy (e.g. an <code>ATTEST_KEY</code> env var) and implement
        <code>GET /attest?nonce=&lt;n&gt;</code> &rarr; <code>{ "proof": HMAC_SHA256(ATTEST_KEY, n) }</code> as lowercase
        hex. Sharing code is fine &mdash; redeploy it with <em>your</em> key.
      </p>
      <pre class="small border rounded p-2 mb-3 text-break">${m||"(open this question while signed in to load your key)"}</pre>

      <h6 class="fw-semibold mt-4">Deploy it (your setup)</h6>
      <p class="small">
        Host anywhere public (Cloudflare Workers, Vercel, a Hugging Face Space). We play <strong>6 fresh
        games</strong> with new secrets each grading run, so luck and replay do not help &mdash; only a
        genuinely deductive solver clears the bound game after game.
      </p>

      <h6 class="fw-semibold mt-4">Grading (total-score-only)</h6>
      <p class="small">
        Per game: solved in &le;7 guesses = full credit; 8&ndash;10 = half; 11&ndash;12 = a little; not solved
        in 12 = none. Your score is the average over the 6 games. Check/Save use at most ${W.max}
        attempts per ${W.hours} hours.
      </p>

      <div class="mb-3">
        <label for="${n}" class="form-label fw-semibold">Base URL of your deployed solver</label>
        <input type="url" class="form-control font-monospace" id="${n}" name="${n}" spellcheck="false" placeholder="https://your-solver.example.workers.dev" />
      </div>
    </div>
  `;return{id:n,title:d,weight:r,question:h,checkLimit:W,answer:async e=>{let o=await fetch("/backendVerify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:a.email,quizSign:a.quizSign,quiz:a.quiz,response:e,weight:r,questionId:n})}),i=await o.json();if(!o.ok)throw new Error(i.error||"Verification failed.");return i}}}var W,Te=A(()=>{"use strict";W={max:8,hours:24}});var qe=E(($e,F)=>{(function(a,r,n){function d(e){var o=this,i=l();o.next=function(){var t=2091639*o.s0+o.c*23283064365386963e-26;return o.s0=o.s1,o.s1=o.s2,o.s2=t-(o.c=t|0)},o.c=1,o.s0=i(" "),o.s1=i(" "),o.s2=i(" "),o.s0-=i(e),o.s0<0&&(o.s0+=1),o.s1-=i(e),o.s1<0&&(o.s1+=1),o.s2-=i(e),o.s2<0&&(o.s2+=1),i=null}function m(e,o){return o.c=e.c,o.s0=e.s0,o.s1=e.s1,o.s2=e.s2,o}function h(e,o){var i=new d(e),t=o&&o.state,s=i.next;return s.int32=function(){return i.next()*4294967296|0},s.double=function(){return s()+(s()*2097152|0)*11102230246251565e-32},s.quick=s,t&&(typeof t=="object"&&m(t,i),s.state=function(){return m(i,{})}),s}function l(){var e=4022871197,o=function(i){i=String(i);for(var t=0;t<i.length;t++){e+=i.charCodeAt(t);var s=.02519603282416938*e;e=s>>>0,s-=e,s*=e,e=s>>>0,s-=e,e+=s*4294967296}return(e>>>0)*23283064365386963e-26};return o}r&&r.exports?r.exports=h:n&&n.amd?n(function(){return h}):this.alea=h})($e,typeof F=="object"&&F,typeof define=="function"&&define)});var Ae=E((Ce,K)=>{(function(a,r,n){function d(l){var e=this,o="";e.x=0,e.y=0,e.z=0,e.w=0,e.next=function(){var t=e.x^e.x<<11;return e.x=e.y,e.y=e.z,e.z=e.w,e.w^=e.w>>>19^t^t>>>8},l===(l|0)?e.x=l:o+=l;for(var i=0;i<o.length+64;i++)e.x^=o.charCodeAt(i)|0,e.next()}function m(l,e){return e.x=l.x,e.y=l.y,e.z=l.z,e.w=l.w,e}function h(l,e){var o=new d(l),i=e&&e.state,t=function(){return(o.next()>>>0)/4294967296};return t.double=function(){do var s=o.next()>>>11,c=(o.next()>>>0)/4294967296,u=(s+c)/(1<<21);while(u===0);return u},t.int32=o.next,t.quick=t,i&&(typeof i=="object"&&m(i,o),t.state=function(){return m(o,{})}),t}r&&r.exports?r.exports=h:n&&n.amd?n(function(){return h}):this.xor128=h})(Ce,typeof K=="object"&&K,typeof define=="function"&&define)});var Ee=E((je,X)=>{(function(a,r,n){function d(l){var e=this,o="";e.next=function(){var t=e.x^e.x>>>2;return e.x=e.y,e.y=e.z,e.z=e.w,e.w=e.v,(e.d=e.d+362437|0)+(e.v=e.v^e.v<<4^(t^t<<1))|0},e.x=0,e.y=0,e.z=0,e.w=0,e.v=0,l===(l|0)?e.x=l:o+=l;for(var i=0;i<o.length+64;i++)e.x^=o.charCodeAt(i)|0,i==o.length&&(e.d=e.x<<10^e.x>>>4),e.next()}function m(l,e){return e.x=l.x,e.y=l.y,e.z=l.z,e.w=l.w,e.v=l.v,e.d=l.d,e}function h(l,e){var o=new d(l),i=e&&e.state,t=function(){return(o.next()>>>0)/4294967296};return t.double=function(){do var s=o.next()>>>11,c=(o.next()>>>0)/4294967296,u=(s+c)/(1<<21);while(u===0);return u},t.int32=o.next,t.quick=t,i&&(typeof i=="object"&&m(i,o),t.state=function(){return m(o,{})}),t}r&&r.exports?r.exports=h:n&&n.amd?n(function(){return h}):this.xorwow=h})(je,typeof X=="object"&&X,typeof define=="function"&&define)});var ze=E((Ie,Q)=>{(function(a,r,n){function d(l){var e=this;e.next=function(){var i=e.x,t=e.i,s,c,u;return s=i[t],s^=s>>>7,c=s^s<<24,s=i[t+1&7],c^=s^s>>>10,s=i[t+3&7],c^=s^s>>>3,s=i[t+4&7],c^=s^s<<7,s=i[t+7&7],s=s^s<<13,c^=s^s<<9,i[t]=c,e.i=t+1&7,c};function o(i,t){var s,c,u=[];if(t===(t|0))c=u[0]=t;else for(t=""+t,s=0;s<t.length;++s)u[s&7]=u[s&7]<<15^t.charCodeAt(s)+u[s+1&7]<<13;for(;u.length<8;)u.push(0);for(s=0;s<8&&u[s]===0;++s);for(s==8?c=u[7]=-1:c=u[s],i.x=u,i.i=0,s=256;s>0;--s)i.next()}o(e,l)}function m(l,e){return e.x=l.x.slice(),e.i=l.i,e}function h(l,e){l==null&&(l=+new Date);var o=new d(l),i=e&&e.state,t=function(){return(o.next()>>>0)/4294967296};return t.double=function(){do var s=o.next()>>>11,c=(o.next()>>>0)/4294967296,u=(s+c)/(1<<21);while(u===0);return u},t.int32=o.next,t.quick=t,i&&(i.x&&m(i,o),t.state=function(){return m(o,{})}),t}r&&r.exports?r.exports=h:n&&n.amd?n(function(){return h}):this.xorshift7=h})(Ie,typeof Q=="object"&&Q,typeof define=="function"&&define)});var Re=E((Oe,Z)=>{(function(a,r,n){function d(l){var e=this;e.next=function(){var i=e.w,t=e.X,s=e.i,c,u;return e.w=i=i+1640531527|0,u=t[s+34&127],c=t[s=s+1&127],u^=u<<13,c^=c<<17,u^=u>>>15,c^=c>>>12,u=t[s]=u^c,e.i=s,u+(i^i>>>16)|0};function o(i,t){var s,c,u,x,g,v=[],k=128;for(t===(t|0)?(c=t,t=null):(t=t+"\0",c=0,k=Math.max(k,t.length)),u=0,x=-32;x<k;++x)t&&(c^=t.charCodeAt((x+32)%t.length)),x===0&&(g=c),c^=c<<10,c^=c>>>15,c^=c<<4,c^=c>>>13,x>=0&&(g=g+1640531527|0,s=v[x&127]^=c+g,u=s==0?u+1:0);for(u>=128&&(v[(t&&t.length||0)&127]=-1),u=127,x=512;x>0;--x)c=v[u+34&127],s=v[u=u+1&127],c^=c<<13,s^=s<<17,c^=c>>>15,s^=s>>>12,v[u]=c^s;i.w=g,i.X=v,i.i=u}o(e,l)}function m(l,e){return e.i=l.i,e.w=l.w,e.X=l.X.slice(),e}function h(l,e){l==null&&(l=+new Date);var o=new d(l),i=e&&e.state,t=function(){return(o.next()>>>0)/4294967296};return t.double=function(){do var s=o.next()>>>11,c=(o.next()>>>0)/4294967296,u=(s+c)/(1<<21);while(u===0);return u},t.int32=o.next,t.quick=t,i&&(i.X&&m(i,o),t.state=function(){return m(o,{})}),t}r&&r.exports?r.exports=h:n&&n.amd?n(function(){return h}):this.xor4096=h})(Oe,typeof Z=="object"&&Z,typeof define=="function"&&define)});var Le=E((_e,ee)=>{(function(a,r,n){function d(l){var e=this,o="";e.next=function(){var t=e.b,s=e.c,c=e.d,u=e.a;return t=t<<25^t>>>7^s,s=s-c|0,c=c<<24^c>>>8^u,u=u-t|0,e.b=t=t<<20^t>>>12^s,e.c=s=s-c|0,e.d=c<<16^s>>>16^u,e.a=u-t|0},e.a=0,e.b=0,e.c=-1640531527,e.d=1367130551,l===Math.floor(l)?(e.a=l/4294967296|0,e.b=l|0):o+=l;for(var i=0;i<o.length+20;i++)e.b^=o.charCodeAt(i)|0,e.next()}function m(l,e){return e.a=l.a,e.b=l.b,e.c=l.c,e.d=l.d,e}function h(l,e){var o=new d(l),i=e&&e.state,t=function(){return(o.next()>>>0)/4294967296};return t.double=function(){do var s=o.next()>>>11,c=(o.next()>>>0)/4294967296,u=(s+c)/(1<<21);while(u===0);return u},t.int32=o.next,t.quick=t,i&&(typeof i=="object"&&m(i,o),t.state=function(){return m(o,{})}),t}r&&r.exports?r.exports=h:n&&n.amd?n(function(){return h}):this.tychei=h})(_e,typeof ee=="object"&&ee,typeof define=="function"&&define)});var Me=E(()=>{});var Ye=E((Pe,B)=>{(function(a,r,n){var d=256,m=6,h=52,l="random",e=n.pow(d,m),o=n.pow(2,h),i=o*2,t=d-1,s;function c(p,f,S){var b=[];f=f==!0?{entropy:!0}:f||{};var y=v(g(f.entropy?[p,R(r)]:p??k(),3),b),w=new u(b),T=function(){for(var $=w.g(m),C=e,q=0;$<o;)$=($+q)*d,C*=d,q=w.g(1);for(;$>=i;)$/=2,C/=2,q>>>=1;return($+q)/C};return T.int32=function(){return w.g(4)|0},T.quick=function(){return w.g(4)/4294967296},T.double=T,v(R(w.S),r),(f.pass||S||function($,C,q,z){return z&&(z.S&&x(z,w),$.state=function(){return x(w,{})}),q?(n[l]=$,C):$})(T,y,"global"in f?f.global:this==n,f.state)}function u(p){var f,S=p.length,b=this,y=0,w=b.i=b.j=0,T=b.S=[];for(S||(p=[S++]);y<d;)T[y]=y++;for(y=0;y<d;y++)T[y]=T[w=t&w+p[y%S]+(f=T[y])],T[w]=f;(b.g=function($){for(var C,q=0,z=b.i,M=b.j,L=b.S;$--;)C=L[z=t&z+1],q=q*d+L[t&(L[z]=L[M=t&M+C])+(L[M]=C)];return b.i=z,b.j=M,q})(d)}function x(p,f){return f.i=p.i,f.j=p.j,f.S=p.S.slice(),f}function g(p,f){var S=[],b=typeof p,y;if(f&&b=="object")for(y in p)try{S.push(g(p[y],f-1))}catch{}return S.length?S:b=="string"?p:p+"\0"}function v(p,f){for(var S=p+"",b,y=0;y<S.length;)f[t&y]=t&(b^=f[t&y]*19)+S.charCodeAt(y++);return R(f)}function k(){try{var p;return s&&(p=s.randomBytes)?p=p(d):(p=new Uint8Array(d),(a.crypto||a.msCrypto).getRandomValues(p)),R(p)}catch{var f=a.navigator,S=f&&f.plugins;return[+new Date,a,S,a.screen,R(r)]}}function R(p){return String.fromCharCode.apply(0,p)}if(v(n.random(),r),typeof B=="object"&&B.exports){B.exports=c;try{s=Me()}catch{}}else typeof define=="function"&&define.amd?define(function(){return c}):n["seed"+l]=c})(typeof self<"u"?self:Pe,[],Math)});var Ue=E((Ht,Ne)=>{var bt=qe(),wt=Ae(),vt=Ee(),xt=ze(),kt=Re(),St=Le(),_=Ye();_.alea=bt;_.xor128=wt;_.xorwow=vt;_.xorshift7=xt;_.xor4096=kt;_.tychei=St;Ne.exports=_});function He({user:a,id:r,version:n,weight:d}){return async m=>{let h=await fetch("/backendVerify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:a.email,quizSign:a.quizSign,quiz:a.quiz,questionId:r,version:n,weight:d,response:m})}),l=await h.json();if(!h.ok)throw new Error(l.error||"Unable to verify.");return l}}var Tt,De=A(()=>{"use strict";Tt=et(Ue(),1)});var We={};j(We,{default:()=>Ct});import{html as $t}from"https://cdn.jsdelivr.net/npm/lit-html@3/lit-html.js";async function Ct({user:a,weight:r=1}){let n="q-tds-video-finder-server",d="Skill Quest: Teach a Small Model to Find the Moment in the TDS Videos",m=$t`
    <p>A student posts a doubt on the forum: <em>"Where in the lectures do they show how to deploy an app to Google Cloud?"</em>
      The answer is somewhere in hours of TDS video. Write a <strong>skill</strong> that lets a small AI agent find it within
      <strong>${O.seconds} seconds</strong> and reply with <strong>YouTube links that start at the right moment</strong>.</p>
    <p>A skill is a text file (usually Markdown, <code>SKILL.md</code>) of instructions that an agent reads before it starts work. The agent cannot
      watch videos or search them by itself, so <strong>you build and host the data</strong>: the transcripts of the TDS videos, in
      whatever form helps, on a server or site you run. Your skill tells the agent how to fetch what it needs from there.</p>

    <h3 class="h5 mt-4">What we run</h3>
    <ul>
      <li><strong>The agent.</strong> After the deadline, we run your skill as an agent in a container with basic bash tools such as
        <code>curl</code> and network access. Your skill is its instructions, and your server is its source of data.</li>
      <li><strong>The model.</strong> One small language model (SLM), such as <strong>Qwen 4</strong>, run as the agent. It follows
        short, concrete steps well and long or vague ones badly.</li>
      <li><strong>The limits.</strong> <strong>${O.seconds} seconds</strong> per doubt, and no more than <strong>${O.freeMegabytes} MB</strong>
        of free space in the container. So the agent should fetch small answers, not whole datasets.</li>
      <li><strong>The doubts.</strong> ${O.tests} real doubts from the TDS Discourse forum, or common doubts students ask, given to
        the agent as plain questions. <strong>All videos on the official TDS site count</strong>, old and new,
        not just the recent live sessions. This includes any added up to the day we grade, so keep your data and server up to date.</li>
    </ul>

    <h3 class="h5 mt-4">What the agent must reply</h3>
    <p>JSON: the doubt, and <strong>at most ${O.maxLinks} YouTube links, each with a timestamp</strong>, best match first.
      <code>t</code> is the second where the discussion begins. Only the first ${O.maxLinks} different links are read.</p>
    <pre class="border rounded p-2 bg-body-tertiary"><code>{
  "question": "Where do they show how to deploy an app to Google Cloud?",
  "links": [
    "https://www.youtube.com/watch?v=VIDEO_ID&amp;t=1234s",
    "https://www.youtube.com/watch?v=OTHER_ID&amp;t=95s"
  ]
}</code></pre>

    <h3 class="h5 mt-4">How it is marked</h3>
    <ul>
      <li>A link <strong>hits</strong> if it is an eligible TDS video and YouTube's English transcript (auto-generated counts) shows the
        doubt's topic being discussed within <strong>2.5 minutes before or after</strong> the timestamp.</li>
      <li>One hit among the links is <strong>full marks for that doubt</strong>. Your mark is the <strong>average over the ${O.tests}
        doubts</strong>. A reply that is not valid JSON scores 0 for that doubt.</li>
    </ul>

    <h3 class="h5 mt-4">What you submit</h3>
    <p>The <strong>HTTPS URL of your skill</strong>. It can be any URL that serves your skill, and it does not have to be listed or
      findable anywhere. We run a simple GET request on it, like <code>curl -L &lt;your URL&gt;</code>, and <strong>whatever text comes back is your skill</strong>.</p>
    <ul>
      <li>A plain GET must work with no login or password, and what comes back must be <strong>no larger than ${O.skillKilobytes} KB</strong>.</li>
      <li><strong>Check</strong> makes that request and expects content within a few seconds. If it cannot reach your host at that
        moment, it warns you but still lets you Save. Your URL is saved when you press Save.</li>
      <li>We fetch the URL <strong>once, soon after the deadline</strong>, and use your data server while we grade. Keep it running and
        do not change the skill after the deadline.</li>
      <li><strong>Everyone submits their own skill.</strong> You may discuss ideas and collaborate, but the skill you submit must be
        yours. If two students are found submitting the same skill, using the same data server or the same URL,
        <strong>both get 0</strong>.</li>
      <li><strong>You are responsible for your skill and your data.</strong> The URL does not have to be public: you may use a link
        that is hard to guess. Looking after it, and your data server, is up to you. If someone else ends up submitting or using
        yours, you both get 0. Keep API keys and other secrets out of the skill, and do not aim instructions at us or the marking
        process rather than at the agent: that earns 0.</li>
    </ul>
    <label class="form-label" for="${n}"><strong>URL of your skill</strong></label>
    <input class="form-control font-monospace" type="text" inputmode="url" autocomplete="off" spellcheck="false"
      id="${n}" name="${n}" placeholder="https://example.com/my-skill.md" maxlength="${qt}">
    <div class="form-text">HTTPS only.</div>

    <p class="mt-3">You are expected to <strong>research and experiment</strong>: build the data, try different designs, run an SLM with
      <code>curl</code> yourself, time it against real doubts, and keep what works.</p>
    <p class="mt-3">Check alone records nothing: press <strong>Save</strong>. We use the last URL you saved in time.</p>
  `,h=He({user:a,id:n,weight:r});return{id:n,title:d,weight:r,question:m,answer:h}}var qt,O,Be=A(()=>{"use strict";De();qt=2048,O={seconds:120,freeMegabytes:100,tests:20,maxLinks:5,skillKilobytes:100}});var Je={};j(Je,{checkLimit:()=>V,default:()=>At});import{html as J}from"https://cdn.jsdelivr.net/npm/lit-html@3/lit-html.js";async function At({user:a,weight:r=2,version:n=""}){let d="q-tiniest-brain-server",m="The tiniest brain",h=null,l="";try{let s=await fetch(`/questionData?${new URLSearchParams({email:a.email,quizSign:a.quizSign||"",questionId:d})}`);if(!s.ok)throw new Error;h=await s.json()}catch{l="Could not load your characters. Sign in and reload the page."}let e=h?.bands??[],o=async s=>{s.stopPropagation();let c=s.currentTarget.files?.[0],u=document.getElementById(`${d}-status`),x=document.getElementById(d);if(c)try{if(c.size>h.max_json)throw new Error(`This file is larger than ${h.max_json/1e3} KB.`);let g=JSON.parse(await c.text());if(!g?.tensors||!Array.isArray(g.layers))throw new Error;x.value=JSON.stringify(g),x.dispatchEvent(new Event("input",{bubbles:!0})),u.textContent=`${c.name} is ready. Select Check to see your mark.`,u.className="form-text text-success"}catch(g){u.textContent=g instanceof SyntaxError||!g.message?"This is not a model file. Use the model.json that your script writes.":g.message,u.className="form-text text-danger"}},i=J`
    <p class="lead">Train an AI model that reads handwriting, and make it as small as you can.</p>
    <p>Reading handwriting is easy for a large model. <strong>Can you do it in ${e[0]?.[0]??"a few hundred"} bytes?</strong> That is about ${Math.round((e[0]?.[0]??300)/6)} words of plain text.</p>
    <div class="card mb-3"><div class="card-header fw-semibold">Your 10 characters</div><div class="card-body">
      ${l?J`<span class="text-danger">${l}</span>`:J`<code class="fs-4 user-select-all">${h.characters}</code>
        <p class="mb-0 mt-2">Your model must give 10 scores, in this order. Only you have this set.</p>`}</div></div>

    <h3 class="h5">Start here</h3>
    <ol>
      <li>Download <a href="/tiniest-brain-starter.py" download>tiniest-brain-starter.py</a> and run <code>uv run tiniest-brain-starter.py ${h?.characters??""}</code>.
        It downloads the handwriting, trains a simple model and writes <code>model.json</code>. No graphics card is needed.</li>
      <li>That model is accurate but too big. Make it smaller, and use the script's own check to measure it.</li>
      <li>Upload <code>model.json</code> below and select <strong>Check</strong>.</li>
    </ol>

    <h3 class="h5">Marks</h3>
    <p>Your model must read at least <strong>${(h?.min_accuracy??.95)*100}%</strong> of 1,000 handwritten characters correctly. These images are not in your download. We move, turn and resize each one a little. Then size decides your mark:</p>
    <table class="table table-sm w-auto"><thead><tr><th>Size</th><th>Marks</th></tr></thead><tbody>
      ${[...e].reverse().map(([s,c])=>J`<tr><td>${s.toLocaleString("en-IN")} bytes or fewer</td><td>${r*c}</td></tr>`)}</tbody></table>
    <p>The same model always gets the same result. You have ${V.max} checks every ${V.hours} hours, and Save uses one.</p>

    <details class="mb-3"><summary class="text-primary" style="display:list-item">How we count bytes, and what a model may contain</summary>
      <ul class="mt-2">
        <li>Each tensor stores whole numbers with 1 to 8 <code>bits</code> each, plus one <code>scale</code>. It costs its count × bits ÷ 8, rounded up, plus 4 bytes.</li>
        <li>With 1 bit, values are −1 or 1. With <em>b</em> bits, they run from −2<sup>b−1</sup> to 2<sup>b−1</sup>−1.</li>
        <li>Several layers may use the same tensor. It counts once.</li>
        <li>Layers: <code>conv</code> (out, kernel, stride, pad, groups), <code>dense</code>, <code>scale</code> (one multiplier per channel), <code>maxpool</code> and <code>avgpool</code> (a size or <code>"all"</code>),
          <code>relu</code>, <code>abs</code> and <code>tanh</code>. The first three take a <code>weight</code> and an optional <code>bias</code>.</li>
        <li>The input is 1 × 14 × 14, from 0 to 1. Use at most 24 layers and 300,000 multiplications for each image.</li>
      </ul></details>
    <p>You may use AI tools and any method. Useful words to look up: quantisation-aware training, depthwise convolution, weight sharing, distillation.</p>

    <label class="form-label fw-semibold" for="${d}-file">Your model.json</label>
    <input class="form-control" type="file" id="${d}-file" accept=".json,application/json" @change=${o}>
    <div class="form-text" id="${d}-status" role="status"></div>
    <input type="hidden" name="${d}" id="${d}">
  `;return{id:d,title:m,weight:r,question:i,checkLimit:V,answer:async s=>{if(!s)throw new Error("Choose your model file first.");let c=await fetch("/backendVerify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:a.email,quizSign:a.quizSign,quiz:a.quiz,questionId:d,version:n,weight:r,response:s})}),u=await c.json();if(!c.ok)throw new Error(u.error||"Unable to verify.");return u}}}var V,Ve=A(()=>{"use strict";V={max:10,hours:24}});import{html as I,render as tt}from"https://cdn.jsdelivr.net/npm/lit-html@3/lit-html.js";var te=(a,r)=>`${a} ${a==1?"mark":"marks"}`+(r===void 0?"":` \xB7 Bonus: ${r} ${r==1?"mark":"marks"}`);function oe(a,r){let n=I`<ol class="mt-3">
    ${a.map(({id:h,title:l,weight:e,bonus:o})=>I`<li><a href="#h${h}">${l}</a> (${te(e,o)})</li>`)}
  </ol>`,d=[I`<h1 class="display-6">Questions</h1>`,n,...a.map(({id:h,title:l,weight:e,bonus:o,bonusMessage:i,question:t,help:s,deadline:c},u)=>(s&&!Array.isArray(s)&&(s=[s]),I`
        <details class="card my-5" data-question="${h}" id="h${h}" open>
          <summary class="card-header d-flex align-items-center gap-2">
            <span class="badge text-bg-primary">${u+1}</span>
            <span class="flex-grow-1">${l} (${te(e,o)})</span>
            ${c?I`<small class="text-body-secondary text-end ms-auto">
              Due <time datetime=${c}>${new Date(c).toLocaleString("en-IN",{timeZone:"Asia/Kolkata",dateStyle:"medium",timeStyle:"short"})} IST</time>
            </small>`:""}
            <span class="badge text-bg-success solved-badge d-none"><i class="bi bi-check-circle-fill me-1"></i>Solved</span>
            <i class="bi bi-chevron-up question-chevron" aria-hidden="true"></i>
          </summary>
          ${o===void 0?"":I`<div class="alert alert-info m-3 mb-0" role="note">
            <strong>Bonus question.</strong> This question carries <strong>0 regular marks</strong>.
            ${i||(o?I`Students who attempted it will receive <strong>${o} bonus ${o==1?"mark":"marks"}</strong>, awarded separately (not included in the exam score).`:I`It originally carried 0 marks, so no additional bonus marks are available. Participation is still recorded.`)}
          </div>`}
          ${s?s.map(x=>I`<div class="card-body border-bottom">${x}</div>`):""}
          <div class="card-body">${t}</div>
          <div class="card-footer d-flex">
            <button type="button" class="btn btn-primary check-answer" data-question="${h}">Check</button>
          </div>
        </details>
      `))],m={index:n,questions:d};for(let[h,l]of r)tt(m[l],h)}async function Gt(a,r){let n=[await Promise.resolve().then(()=>(ae(),se)).then(d=>d.default({user:a,weight:1})),await Promise.resolve().then(()=>(le(),ie)).then(d=>d.default({user:a,weight:1})),await Promise.resolve().then(()=>(ue(),de)).then(d=>d.default({user:a,weight:1})),await Promise.resolve().then(()=>(pe(),me)).then(d=>d.default({user:a,weight:2})),await Promise.resolve().then(()=>(fe(),ge)).then(d=>d.default({user:a,weight:2})),await Promise.resolve().then(()=>(ve(),we)).then(d=>d.default({user:a,weight:2})),await Promise.resolve().then(()=>(ke(),xe)).then(d=>d.default({user:a,weight:2})),await Promise.resolve().then(()=>(Te(),Se)).then(d=>d.default({user:a,weight:2})),await Promise.resolve().then(()=>(Be(),We)).then(d=>d.default({user:a,weight:2})),await Promise.resolve().then(()=>(Ve(),Je)).then(d=>d.default({user:a,weight:2}))];return oe(n,r),Object.fromEntries(n.map(({id:d,...m})=>[d,m]))}export{Gt as questions};
