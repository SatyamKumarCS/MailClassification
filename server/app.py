"""
FastAPI application for the MailSort OpenEnv environment.

Exposes the standard OpenEnv HTTP endpoints:
  POST /reset  — start a new episode
  POST /step   — submit an action
  GET  /state  — get current episode state
  GET  /health — liveness probe

When openenv-core is installed, create_app() provides additional
WebSocket support and a built-in web UI.
"""

from __future__ import annotations

import os
import sys

# Ensure root is on path so `models` is importable inside the server package
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from models import MailSortAction, MailSortObservation, MailSortState
from server.environment import MailSortEnvironment

# Web UI HTML (served at GET /)

MAILSORT_UI_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MailSort — Enterprise Email Triage</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<style>
:root {
  --bg-main: #09090b;
  --bg-card: rgba(24, 24, 27, 0.6);
  --border-light: rgba(255, 255, 255, 0.1);
  --text-main: #fafafa;
  --text-muted: #a1a1aa;
  --accent-primary: #6366f1;
  --accent-hover: #4f46e5;
  --gradient-btn: linear-gradient(135deg, #6366f1, #8b5cf6);
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { 
  font-family: 'Inter', sans-serif; 
  background-color: var(--bg-main); 
  color: var(--text-main); 
  min-height: 100vh;
  position: relative;
  overflow-x: hidden;
}
body::before {
  content: ''; position: absolute; top: -150px; left: -100px; width: 500px; height: 500px;
  background: radial-gradient(circle, rgba(99,102,241,0.15) 0%, rgba(0,0,0,0) 70%);
  z-index: -1;
}
body::after {
  content: ''; position: absolute; bottom: 100px; right: -150px; width: 600px; height: 600px;
  background: radial-gradient(circle, rgba(139,92,246,0.1) 0%, rgba(0,0,0,0) 70%);
  z-index: -1;
}
header {
  border-bottom: 1px solid var(--border-light);
  padding: 24px 32px;
  background: rgba(9, 9, 11, 0.8);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  position: sticky; top: 0; z-index: 100;
  display: flex; flex-direction: column; gap: 4px;
}
header h1 { font-size: 1.5rem; font-weight: 700; background: linear-gradient(135deg, #fff, #c4b5fd); -webkit-background-clip: text; -webkit-text-fill-color: transparent; display: flex; align-items: center; }
header .env-badge {
  background: rgba(99, 102, 241, 0.2); color: #c4b5fd; border: 1px solid rgba(99,102,241,0.3);
  padding: 2px 10px; border-radius: 20px; font-size: 0.72rem; font-weight: 600; margin-left: 12px; letter-spacing: 0.05em;
  -webkit-text-fill-color: initial;
}
header p { color: var(--text-muted); font-size: 0.9rem; font-weight: 400; }
.wrap { max-width: 960px; margin: 0 auto; padding: 32px 20px; }
.tabs { display: flex; gap: 8px; margin-bottom: 24px; padding-bottom: 16px; border-bottom: 1px solid var(--border-light); }
.tab { 
  padding: 8px 20px; border-radius: 8px; cursor: pointer; font-size: 0.9rem; font-weight: 500; 
  color: var(--text-muted); transition: all 0.2s ease; position: relative;
}
.tab:hover { color: var(--text-main); background: rgba(255,255,255,0.05); }
.tab.on { color: var(--text-main); font-weight: 600; }
.tab.on::after { content: ''; position: absolute; bottom: -17px; left: 0; right: 0; height: 2px; background: var(--accent-primary); border-radius: 2px; }
.card { 
  background: var(--bg-card); border: 1px solid var(--border-light); 
  border-radius: 12px; padding: 24px; margin-bottom: 20px;
  backdrop-filter: blur(10px); box-shadow: 0 4px 6px rgba(0,0,0,0.2);
}
.card h2 { font-size: 0.85rem; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 16px; display: flex; align-items: center; gap: 8px; }
.card h2::before { content: ''; display: inline-block; width: 6px; height: 6px; border-radius: 50%; background: var(--accent-primary); }
.row { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
.task-btn { 
  padding: 10px 18px; border-radius: 8px; border: 1px solid var(--border-light); 
  background: rgba(24, 24, 27, 0.4); color: var(--text-muted); cursor: pointer; 
  font-size: 0.9rem; font-weight: 500; transition: all 0.2s ease; display: flex; align-items: center; gap: 8px;
}
.task-btn:hover { border-color: rgba(99,102,241,0.5); color: var(--text-main); }
.task-btn.on { border-color: var(--accent-primary); background: rgba(99, 102, 241, 0.1); color: #fff; box-shadow: 0 0 15px rgba(99, 102, 241, 0.2); }
.diff { font-size: 0.65rem; font-weight: 700; padding: 2px 8px; border-radius: 12px; letter-spacing: 0.05em; }
.e { background: rgba(16, 185, 129, 0.1); color: #34d399; border: 1px solid rgba(16,185,129,0.2); }
.m { background: rgba(245, 158, 11, 0.1); color: #fbbf24; border: 1px solid rgba(245,158,11,0.2); }
.h { background: rgba(239, 68, 68, 0.1); color: #f87171; border: 1px solid rgba(239,68,68,0.2); }
.btn { padding: 10px 24px; border-radius: 8px; border: none; font-weight: 600; font-size: 0.9rem; cursor: pointer; transition: all 0.2s ease; display: inline-flex; align-items: center; gap: 8px; }
.btn-p { background: var(--gradient-btn); color: #fff; box-shadow: 0 4px 10px rgba(99,102,241,0.3); }
.btn-p:hover { transform: translateY(-1px); box-shadow: 0 6px 15px rgba(99,102,241,0.4); }
.btn-p:active { transform: translateY(0); }
.btn-p:disabled { opacity: 0.5; cursor: not-allowed; transform: none; box-shadow: none; }
.btn-s { background: rgba(255,255,255,0.05); color: var(--text-main); border: 1px solid var(--border-light); }
.btn-s:hover { background: rgba(255,255,255,0.1); }
.email { background: rgba(0,0,0,0.2); border: 1px solid rgba(255,255,255,0.05); border-radius: 10px; padding: 16px; margin-bottom: 12px; transition: transform 0.2s ease; }
.email:hover { transform: translateX(2px); border-color: rgba(99,102,241,0.3); }
.email .header-row { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 6px; }
.email .eid { font-size: 0.75rem; color: #a5b4fc; font-weight: 600; background: rgba(99,102,241,0.15); padding: 2px 8px; border-radius: 6px; }
.email .subj { font-weight: 600; font-size: 1rem; color: #fff; flex: 1; margin-left: 12px; }
.email .from { font-size: 0.85rem; color: var(--text-muted); margin-bottom: 10px; display: flex; align-items: center; gap: 6px; }
.email .from::before { content: '✉'; font-size: 0.9rem; opacity: 0.7; }
.email .body { font-size: 0.9rem; color: #d4d4d8; line-height: 1.6; margin-top: 8px; max-height: 80px; overflow: hidden; position: relative; padding: 12px; background: rgba(0,0,0,0.15); border-radius: 6px; border-left: 3px solid #3f3f46; font-family: 'Inter', monospace; white-space: pre-wrap; }
.email .body::after { content: ''; position: absolute; bottom: 0; left: 0; right: 0; height: 30px; background: linear-gradient(transparent, rgba(14,14,16,1)); }
textarea { width: 100%; background: #000; border: 1px solid var(--border-light); border-radius: 8px; color: #a5b4fc; padding: 16px; font-family: 'Menlo', 'Monaco', 'Courier New', monospace; font-size: 0.85rem; resize: vertical; min-height: 140px; line-height: 1.5; transition: border-color 0.2s ease, box-shadow 0.2s ease; }
textarea:focus { outline: none; border-color: var(--accent-primary); box-shadow: 0 0 0 2px rgba(99,102,241,0.2); }
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 20px; }
.stat { background: var(--bg-card); border: 1px solid var(--border-light); border-radius: 12px; padding: 16px; backdrop-filter: blur(10px); position: relative; overflow: hidden; }
.stat::before { content: ''; position: absolute; top: 0; left: 0; width: 3px; height: 100%; background: var(--accent-primary); opacity: 0.5; }
.stat .lbl { font-size: 0.75rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600; }
.stat .val { font-size: 1.5rem; font-weight: 700; color: #fff; margin-top: 6px; }
.fb { background: rgba(99,102,241,0.05); border-left: 3px solid var(--accent-primary); padding: 14px 18px; border-radius: 0 8px 8px 0; font-size: 0.9rem; color: #e4e4e7; margin-top: 16px; line-height: 1.6; }
.rbar { height: 6px; background: rgba(255,255,255,0.05); border-radius: 3px; margin-top: 12px; overflow: hidden; }
.rfill { height: 100%; border-radius: 3px; background: linear-gradient(90deg, #3b82f6, #10b981); transition: width 0.5s ease-out; }
.banner { margin-top: 20px; padding: 16px 20px; border-radius: 8px; font-weight: 600; font-size: 1rem; display: flex; align-items: center; gap: 10px; animation: slideIn 0.3s ease-out; }
@keyframes slideIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
.ok { background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16,185,129,0.3); color: #34d399; }
.fail { background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239,68,68,0.3); color: #f87171; }
.dots { display: flex; gap: 8px; align-items: center; }
.dot { width: 30px; height: 30px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.8rem; font-weight: 700; background: rgba(255,255,255,0.05); color: var(--text-muted); border: 1px solid var(--border-light); transition: all 0.3s ease; }
.dot.on { background: var(--accent-primary); color: #fff; border-color: var(--accent-primary); box-shadow: 0 0 10px rgba(99,102,241,0.4); transform: scale(1.1); }
.dot.done { background: rgba(16, 185, 129, 0.2); color: #34d399; border-color: rgba(16,185,129,0.4); }
pre { white-space: pre-wrap; word-break: break-all; font-size: 0.85rem; color: #a5b4fc; line-height: 1.6; font-family: 'Menlo', 'Monaco', monospace; }
.code { background: #000; border: 1px solid var(--border-light); border-radius: 8px; padding: 16px; margin-bottom: 16px; position: relative; }
.code .lbl { position: absolute; top: -10px; left: 12px; background: var(--bg-main); padding: 0 8px; font-size: 0.75rem; color: #34d399; font-weight: 600; border-radius: 4px; }
#page-api { display: none; }
#task-desc { margin-top: 14px; font-size: 0.9rem; color: #a1a1aa; line-height: 1.5; padding-left: 14px; border-left: 2px solid rgba(255,255,255,0.1); }
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.2); border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: rgba(255,255,255,0.3); }
</style>
</head>
<body>
<header>
  <h1>MailSort <span class="env-badge">OpenEnv</span></h1>
  <p>Enterprise Email Triage &mdash; 3 tasks &middot; easy to hard &middot; deterministic grading</p>
</header>

<div class="wrap">
  <div class="tabs">
    <div class="tab on" onclick="showPage('ui',this)">Interactive</div>
    <div class="tab" onclick="showPage('api',this)">API & Terminal</div>
  </div>

  <!-- UI PAGE -->
  <div id="page-ui">
    <div class="card">
      <h2>1 &mdash; Choose Task</h2>
      <div class="row">
        <button class="task-btn on" onclick="pickTask('email_classify',this)">Email Classify <span class="diff e">EASY</span></button>
        <button class="task-btn" onclick="pickTask('email_rank',this)">Email Rank <span class="diff m">MEDIUM</span></button>
        <button class="task-btn" onclick="pickTask('email_triage',this)">Email Triage <span class="diff h">HARD</span></button>
      </div>
      <div id="task-desc"></div>
    </div>

    <div class="stats">
      <div class="stat"><div class="lbl">Task</div><div class="val" id="s-task">&#8212;</div></div>
      <div class="stat"><div class="lbl">Step</div><div class="val" id="s-step">&#8212;</div></div>
      <div class="stat"><div class="lbl">Reward</div><div class="val" id="s-rew">&#8212;</div></div>
      <div class="stat"><div class="lbl">Score</div><div class="val" id="s-score">&#8212;</div></div>
    </div>

    <div class="card">
      <h2>2 &mdash; Module Control</h2>
      <div class="row" style="justify-content: space-between;">
        <div class="row">
          <button class="btn btn-p" onclick="doReset()">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-right: 4px"><polygon points="5 3 19 12 5 21 5 3"></polygon></svg> 
            Start Episode
          </button>
        </div>
        <div class="dots" id="dots"></div>
      </div>
    </div>

    <div class="card" id="emails-card" style="display:none">
      <h2>3 &mdash; Inbox Focus</h2>
      <div id="emails-list"></div>
    </div>

    <div class="card" id="action-card" style="display:none">
      <h2>4 &mdash; Execution (JSON)</h2>
      <div id="step-hint" style="font-size:0.9rem;color:#a5b4fc;font-weight:500;margin-bottom:12px;white-space:pre-wrap;background:rgba(99,102,241,0.05);padding:10px 14px;border-radius:6px;border:1px solid rgba(99,102,241,0.2);"></div>
      <textarea id="action-box" rows="6" placeholder="{ ... }"></textarea>
      <div class="row" style="margin-top:16px">
        <button class="btn btn-p" id="submit-btn" onclick="doStep()">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-right: 4px"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>
          Submit Action
        </button>
        <button class="btn btn-s" onclick="autoFill()">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-right: 4px"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
          Auto-fill Template
        </button>
      </div>
      <div id="fb-wrap" style="display:none">
        <div class="fb" id="fb-text"></div>
        <div class="rbar"><div class="rfill" id="rbar" style="width:0%"></div></div>
      </div>
      <div id="banner"></div>
    </div>
  </div>

  <!-- API PAGE -->
  <div id="page-api">
    <div class="card">
      <h2>API Reference</h2>
      <p style="color:var(--text-muted);font-size:0.9rem;margin-bottom:20px;padding-bottom:16px;border-bottom:1px solid var(--border-light)">Base URL: <strong id="base-url" style="color:#a5b4fc"></strong></p>
      
      <div class="code"><div class="lbl">POST /reset</div><pre>curl -X POST BASE_URL/reset \
  -H "Content-Type: application/json" \
  -d '{"task": "email_classify"}'</pre></div>
      
      <div class="code"><div class="lbl">POST /step</div><pre>curl -X POST BASE_URL/step \
  -H "Content-Type: application/json" \
  -d '{"classifications":[{"email_id":"e1_01","category":"urgent","priority":"critical"}]}'</pre></div>
      
      <div class="code"><div class="lbl">GET /health</div><pre>curl BASE_URL/health</pre></div>
      
      <div class="code"><div class="lbl">GET /tasks</div><pre>curl BASE_URL/tasks</pre></div>
      
      <div class="code" style="margin-top: 30px;"><div class="lbl">Run Locally</div><pre>git clone https://github.com/sarcaxticlarka/mailsort-env
cd mailsort-env
python3 -m venv venv && source venv/bin/activate
pip install openai httpx pydantic fastapi uvicorn

export HF_TOKEN="your_token"
export ENV_BASE_URL="BASE_URL"
python3 inference.py</pre></div>
    </div>
  </div>
</div>

<script>
const BASE = window.location.origin;
document.getElementById('base-url').textContent = BASE;
document.querySelectorAll('pre').forEach(p => { p.innerHTML = p.innerHTML.replace(/BASE_URL/g, BASE); });

const TASKS = {
  email_classify:{label:'Classify',steps:1,desc:'Classify a single email into one of 6 categories and assign a priority level.'},
  email_rank:    {label:'Rank',    steps:1,desc:'Rank 5 emails from most to least urgent, and classify each one.'},
  email_triage:  {label:'Triage', steps:3,desc:'3 steps: classify + detect phishing, route to departments, draft a response.'}
};

let task='email_classify', stepCount=0, maxSteps=1, totalReward=0, emails=[];

function showPage(p,el){
  document.getElementById('page-ui').style.display  = p==='ui'?'block':'none';
  document.getElementById('page-api').style.display = p==='api'?'block':'none';
  document.querySelectorAll('.tab').forEach(t=>t.classList.remove('on'));
  el.classList.add('on');
}

function pickTask(t,el){
  task=t;
  document.querySelectorAll('.task-btn').forEach(b=>b.classList.remove('on'));
  el.classList.add('on');
  document.getElementById('task-desc').textContent=TASKS[t].desc;
  document.getElementById('emails-card').style.display='none';
  document.getElementById('action-card').style.display='none';
  document.getElementById('dots').innerHTML='';
  ['s-task','s-step','s-rew','s-score'].forEach(id=>document.getElementById(id).textContent='—');
}

function ss(id,v){document.getElementById(id).textContent=v;}

function renderDots(cur,max){
  if(max<=1){document.getElementById('dots').innerHTML='';return;}
  document.getElementById('dots').innerHTML=
    Array.from({length:max},(_,i)=>'<div class="dot '+(i+1<cur?'done':i+1===cur?'on':'')+'">'+(i+1)+'</div>').join('');
}

function renderEmails(list){
  emails=list;
  document.getElementById('emails-list').innerHTML=list.map(e=>
    '<div class="email"><div class="header-row"><div class="subj">'+e.subject+'</div><div class="eid">'+e.id+'</div></div>'+
    '<div class="from">'+e.sender_email+'</div><div class="body">'+e.body+'</div></div>'
  ).join('');
  document.getElementById('emails-card').style.display='block';
}

function autoFill(){
  let t={};
  if(task==='email_classify'){
    t={classifications:emails.map(e=>({email_id:e.id,category:'urgent',priority:'high'}))};
  }else if(task==='email_rank'){
    t={rankings:emails.map(e=>e.id),classifications:emails.map(e=>({email_id:e.id,category:'routine',priority:'medium'}))};
  }else{
    if(stepCount===0) t={classifications:emails.map(e=>({email_id:e.id,category:'routine',priority:'medium',is_phishing:false}))};
    else if(stepCount===1) t={routings:emails.map(e=>({email_id:e.id,dept:'support'}))};
    else t={response_draft:'Thank you for your urgent escalation. We have received your message and our team is actively investigating. We will provide a full update shortly.'};
  }
  document.getElementById('action-box').value=JSON.stringify(t,null,2);
}

async function doReset(){
  try{
    const r=await fetch(BASE+'/reset',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({task})});
    const d=await r.json();
    const obs=d.observation||d;
    stepCount=0; maxSteps=obs.max_steps||1; totalReward=0;
    document.getElementById('banner').innerHTML='';
    document.getElementById('fb-wrap').style.display='none';
    document.getElementById('action-card').style.display='block';
    document.getElementById('submit-btn').disabled=false;
    document.getElementById('step-hint').textContent=obs.step_description||'';
    ss('s-task',TASKS[task].label); ss('s-step','0/'+maxSteps); ss('s-rew','—'); ss('s-score','—');
    renderDots(1,maxSteps);
    renderEmails((obs.emails||[]).slice(0,task==='email_triage'?3:99));
    autoFill();
  }catch(e){alert('Reset failed: '+e.message);}
}

async function doStep(){
  const raw=document.getElementById('action-box').value.trim();
  let parsed; try{parsed=JSON.parse(raw);}catch(e){alert('Invalid JSON: '+e.message);return;}
  try{
    const r=await fetch(BASE+'/step',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:parsed})});
    const d=await r.json();
    const obs=d.observation||{};
    const reward=parseFloat(d.reward)||0;
    const done=!!d.done;
    stepCount++; totalReward+=reward;
    const score=totalReward/stepCount;
    ss('s-step',stepCount+'/'+maxSteps);
    ss('s-rew',reward.toFixed(2));
    ss('s-score',score.toFixed(2));
    renderDots(done?maxSteps+1:stepCount+1,maxSteps);
    const fb=obs.feedback||obs.last_action_error||'';
    if(fb){
      document.getElementById('fb-text').textContent=fb;
      document.getElementById('fb-wrap').style.display='block';
      document.getElementById('rbar').style.width=Math.round(reward*100)+'%';
    }
    if(done){
      document.getElementById('submit-btn').disabled=true;
      document.getElementById('banner').innerHTML=
        '<div class="banner '+(score>=.5?'ok':'fail')+'">'+(score>=.5?'<svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24" style="margin-right:4px"><polyline points="20 6 9 17 4 12"></polyline></svg> Success':'<svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24" style="margin-right:4px"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg> Episode ended')+
        ' &nbsp;&middot;&nbsp; Score: '+score.toFixed(2)+'/1.00 &nbsp;&middot;&nbsp; '+stepCount+' step'+(stepCount>1?'s':'')+'</div>';
    }else{
      document.getElementById('step-hint').textContent=obs.step_description||'';
      autoFill();
    }
  }catch(e){alert('Step failed: '+e.message);}
}

document.getElementById('task-desc').textContent=TASKS[task].desc;
</script>
</body>
</html>"""

# Try to use openenv-core's create_app for full spec compliance.
# Fall back to a hand-rolled FastAPI app if the package is not installed.

try:
    from openenv.core.env_server import create_app

    app = create_app(
        MailSortEnvironment,  # factory — instantiated per WebSocket session
        MailSortAction,  # action type
        MailSortObservation,  # observation type
        env_name="mailsort-env",
        max_concurrent_envs=10,
    )

    # Add UI route on top of the openenv-core app
    from fastapi.responses import HTMLResponse as _HTMLResponse

    @app.get("/")
    async def _root():
        return _HTMLResponse(content=MAILSORT_UI_HTML)

except ImportError:
    # Fallback: minimal FastAPI implementation that satisfies the OpenEnv HTTP
    # contract (POST /reset, POST /step, GET /state, POST /state).
    # The validator script only checks /reset for a 200 response.

    import json
    from typing import Any, Dict, Optional

    from fastapi import FastAPI, Request
    from fastapi.responses import JSONResponse
    from pydantic import BaseModel

    app = FastAPI(
        title="MailSort — Enterprise Email Triage",
        description=(
            "OpenEnv environment for enterprise email triage. "
            "Tasks: email_classify (easy), email_rank (medium), email_triage (hard)."
        ),
        version="1.0.0",
    )

    # Single shared environment instance for the fallback HTTP server.
    # Production deployments should use openenv-core's WebSocket concurrency.
    _env = MailSortEnvironment()

    # --- Request / response models ---

    class ResetRequest(BaseModel):
        model_config = {"extra": "allow"}
        task: Optional[str] = None
        seed: Optional[int] = None
        episode_id: Optional[str] = None

    class StepRequest(BaseModel):
        model_config = {"extra": "allow"}
        classifications: Optional[list] = None
        rankings: Optional[list] = None
        routings: Optional[list] = None
        response_draft: Optional[str] = None
        metadata: Optional[Dict[str, Any]] = None

    def _obs_to_dict(obs: MailSortObservation) -> Dict[str, Any]:
        if hasattr(obs, "model_dump"):
            return obs.model_dump()
        return obs.dict()

    def _state_to_dict(state: MailSortState) -> Dict[str, Any]:
        if hasattr(state, "model_dump"):
            return state.model_dump()
        return state.dict()

    # --- Endpoints ---

    @app.get("/health")
    async def health() -> Dict[str, str]:
        return {"status": "ok", "env": "mailsort-env"}

    @app.post("/reset")
    async def reset(req: ResetRequest = ResetRequest()) -> JSONResponse:
        obs = _env.reset(
            seed=req.seed,
            episode_id=req.episode_id,
            task=req.task,
        )
        state = _env.state
        return JSONResponse(
            content={
                "observation": _obs_to_dict(obs),
                "reward": 0.0,
                "done": False,
                "state": _state_to_dict(state),
            }
        )

    @app.post("/step")
    async def step(request: Request) -> JSONResponse:
        body = await request.json()
        # Support both {"action": {...}} (openenv-core style) and flat {...}
        if "action" in body and isinstance(body["action"], dict):
            body = body["action"]
        action = MailSortAction(
            classifications=body.get("classifications"),
            rankings=body.get("rankings"),
            routings=body.get("routings"),
            response_draft=body.get("response_draft"),
            metadata=body.get("metadata") or {},
        )
        obs = _env.step(action)
        state = _env.state
        return JSONResponse(
            content={
                "observation": _obs_to_dict(obs),
                "reward": obs.reward,
                "done": obs.done,
                "state": _state_to_dict(state),
            }
        )

    @app.get("/state")
    @app.post("/state")
    async def get_state() -> JSONResponse:
        return JSONResponse(content=_state_to_dict(_env.state))

    @app.get("/tasks")
    async def list_tasks() -> JSONResponse:
        from server.tasks import TASK_REGISTRY

        return JSONResponse(
            content={
                tid: {
                    "id": cfg["id"],
                    "name": cfg["name"],
                    "description": cfg["description"],
                    "difficulty": cfg["difficulty"],
                    "max_steps": cfg["max_steps"],
                }
                for tid, cfg in TASK_REGISTRY.items()
            }
        )

    @app.get("/")
    async def root():
        from fastapi.responses import HTMLResponse

        return HTMLResponse(content=MAILSORT_UI_HTML)


# Entry point for direct execution


def main() -> None:
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
