"""
👑 COMMANDER AI COUNCIL — v5.4 "CYBER COMMAND DOME COMMAND"
=================================================
NAYA IN v5.4 (FULL-WIDTH LAYOUT + ENHANCED HUD ANIMATION)
---------------------------------------------
- New neon cyber theme: deep navy shell, cyan HUD accents, electric purple highlights
- VOICE SYSTEM banner: agar voice packages missing hon to app upar bara red
  banner dikhaye ga (ghalti chhupi rahe gi nahi)
- VOICE DOCTOR (sidebar): ek click mein streamlit version, gtts, mic library,
  aur Google TTS service — sab check ho jata hai
- install_voice_fix.bat: PC par ek click install (voice packages ki takleef khatam)

PICHLE UPGRADE — v5.0 (CYBER OPS UI OVERHAUL)
----------------------------------
- HUD command bar: scan sweep, corner-cut panels, rotating badge ring
- LIVE system ticker, CRT scanlines + lab dot-grid background
- Lab instrument KPI cards, energy-rail pipeline, holo ID agent cards
- Console-style war room feed, HUD tab navigation, angular HUD buttons
- Fonts: Chakra Petch (HUD) + JetBrains Mono (lab data) + Inter (body)

PICHLE UPGRADE — v4.3 (VOICE)
-----------------------------
- 🎙 VOICE INPUT: mic se record (st.audio_input) → Google free speech se text
  (Urdu / Hindi / English mic language options)
- 🔊 AUTO SPEAK: har agent reply + Council report voice mein play hota hai (gTTS)
- 🔊 Manual speak buttons: aakhri jawab / report dobara sunane ke liye
- VOICE CONTROL sidebar: input on/off, auto-speak, mic language, reply voice
- Voice input Streamlit >= 1.40 (st.audio_input) chahiye — guard laga hua hai
NAYA IN v4.2 (REAL TEAM WORK)
-----------------------------
- TEAM FLOOR tab, live status board, WAR ROOM feed, handoffs, TEAM SYNC round
- LIVE MISSION panel, TEAM BRIEFING standup, live agent cards
PICHLE UPGRADES (v4.1 UI + v4.0 engine)
---------------------------------------
- Pro KPI cards, Mission Clock, pipeline stepper, premium sidebar
- API retry logic (429/timeout/5xx), streaming replies, session auto-save
- Plan revision loop, model selector, temperature/max tokens, .md exports
SETUP
-----
1) pip install -r requirements.txt
   (voice: SpeechRecognition + edge-tts; gTTS fallback)
2) .env file: OPENROUTER_API_KEY=sk-or-v1-.....
3) streamlit run app.py
   Pehli baar browser mic permission mange ga — "Allow" karein.
   STT = Google free web speech (1 min tak ki clips best).
   TTS = Edge neural voices (Uzma Urdu / Aria English); gTTS fallback.
"""

import asyncio
import html
import io
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

import requests
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

try:
    import psutil
except ImportError:
    psutil = None

try:
    import speech_recognition as sr_lib
except ImportError:
    sr_lib = None

try:
    from gtts import gTTS
except ImportError:
    gTTS = None

try:
    import edge_tts
except ImportError:
    edge_tts = None

load_dotenv(override=True)

# --- CLOUD DEPLOY SUPPORT (Streamlit Cloud / Cloud Run secrets) ---
# Deploy ke waqt API key st.secrets se aati hai (.env ki zaroorat nahi rehti)
try:
    if "OPENROUTER_API_KEY" in st.secrets:
        os.environ["OPENROUTER_API_KEY"] = str(st.secrets["OPENROUTER_API_KEY"])
    if "OPENROUTER_MODEL" in st.secrets:
        os.environ["OPENROUTER_MODEL"] = str(st.secrets["OPENROUTER_MODEL"])
except Exception:
    pass  # local run: sirf .env chalega

# ================= CONFIG =================

API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
API_URL = "https://openrouter.ai/api/v1/chat/completions"

DEFAULT_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")
MODEL_OPTIONS = [
    "openrouter/free",
    "meta-llama/llama-3.3-70b-instruct:free",
    "deepseek/deepseek-chat-v3-0324:free",
    "google/gemini-2.0-flash-exp:free",
    "qwen/qwen-2.5-72b-instruct:free",
    "mistralai/mistral-small-3.1-24b-instruct:free",
]

MAX_RETRIES = 3        # har AI call kitni baar retry ho
HISTORY_LIMIT = 16     # API ko kitne purane messages context mein bhejne hain
DATA_DIR = "council_data"
SESSION_FILE = os.path.join(DATA_DIR, "session.json")
APP_VERSION = "v5.5"

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    "HTTP-Referer": "http://localhost:8501",
    "X-Title": "Commander AI Cyber Council",
}

ERROR_MARKERS = (
    "⚠️ **API ERROR",
    "⚠️ **AI ERROR",
    "⚠️ **STREAM ERROR",
    "⚠️ **Connection error",
    "⚠️ **OPENROUTER",
)

st.set_page_config(
    page_title="COMMANDER | CYBER COMMAND DOME",
    page_icon="👑",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ================= THEME =================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700&display=swap');
:root {
  --cyan:#19e6ff; --violet:#9d7bff; --green:#3dffa2; --amber:#ffb84d; --red:#ff4d6d;
  --line:rgba(25,230,255,.20); --txt:#eaf6ff; --muted:#7e9bb8;
  --mono:'JetBrains Mono',monospace; --hud:'Chakra Petch',sans-serif;
}
.stApp {
  background:
    radial-gradient(1000px 500px at 12% -8%, rgba(25,230,255,.09), transparent 55%),
    radial-gradient(900px 480px at 88% -4%, rgba(157,123,255,.09), transparent 55%),
    radial-gradient(1300px 700px at 50% 115%, rgba(25,230,255,.05), transparent 60%),
    linear-gradient(180deg,#071321 0%,#01040b 100%);
  color:var(--txt);
}
/* lab dot-matrix grid */
.stApp::before {
  content:""; position:fixed; inset:0; pointer-events:none; z-index:0;
  background-image:
    radial-gradient(rgba(25,230,255,.10) 1px, transparent 1.4px),
    linear-gradient(rgba(25,230,255,.035) 1px, transparent 1px),
    linear-gradient(90deg, rgba(25,230,255,.035) 1px, transparent 1px);
  background-size:56px 56px, 34px 34px, 34px 34px;
  -webkit-mask-image:linear-gradient(180deg, black 0%, rgba(0,0,0,.5) 45%, transparent 90%);
  mask-image:linear-gradient(180deg, black 0%, rgba(0,0,0,.5) 45%, transparent 90%);
}
/* CRT scanlines + vignette */
.stApp::after {
  content:""; position:fixed; inset:0; pointer-events:none; z-index:9999;
  background:
    repeating-linear-gradient(0deg, rgba(160,220,255,.014) 0 1px, transparent 1px 4px),
    radial-gradient(120% 90% at 50% 45%, transparent 62%, rgba(0,3,10,.42) 100%);
}
[data-testid="stSidebar"] {
  background:linear-gradient(180deg,#08182b,#050d1c);
  border-right:1px solid rgba(25,230,255,.35);
}
[data-testid="stSidebar"]::before {
  content:""; position:fixed; top:0; right:0; width:1px; height:100%;
  background:linear-gradient(180deg,transparent, rgba(25,230,255,.55), rgba(157,123,255,.35), transparent);
}
[data-testid="stSidebar"] * { color:#eeddb6; }
.block-container { max-width:1600px; padding-top:1.1rem; padding-bottom:2.2rem; }
h1,h2,h3 { font-family:var(--hud) !important; letter-spacing:.06em; color:#d9faff !important; text-transform:uppercase; }
p,li,label,span { font-family:'Inter',sans-serif; }
[data-testid="stMarkdownContainer"] p code, [data-testid="stCode"] {
  font-family:var(--mono) !important;
}

/* ============ HUD TOPBAR ============ */
.topbar {
  position:relative; overflow:hidden; min-height:118px; box-sizing:border-box;
  display:flex; align-items:center; padding:20px 26px;
  background:linear-gradient(115deg, rgba(0,26,44,.96) 0%, rgba(6,14,38,.95) 60%, rgba(10,10,34,.94) 100%);
  border:1px solid rgba(25,230,255,.55);
  clip-path:polygon(0 0, calc(100% - 30px) 0, 100% 30px, 100% 100%, 30px 100%, 0 calc(100% - 30px));
  box-shadow:0 14px 44px rgba(0,0,0,.45), 0 0 0 1px rgba(25,230,255,.08), inset 0 0 60px rgba(25,230,255,.04);
}
.topbar::before {
  content:""; position:absolute; top:0; left:-40%; width:36%; height:100%;
  background:linear-gradient(105deg, transparent, rgba(25,230,255,.10), transparent);
  animation:hudsweep 5.5s linear infinite;
}
.topbar::after {
  content:""; position:absolute; left:0; right:0; top:0; height:2px;
  background:linear-gradient(90deg, var(--cyan), rgba(157,123,255,.9), var(--cyan));
  opacity:.85;
}
.brand { display:flex; gap:18px; align-items:center; position:relative; }
.brand-badge {
  width:58px; height:58px; border-radius:4px; flex-shrink:0;
  display:flex; align-items:center; justify-content:center; font-size:26px;
  background:linear-gradient(135deg, rgba(25,230,255,.16), rgba(157,123,255,.16));
  border:1px solid rgba(25,230,255,.65); position:relative;
  box-shadow:0 0 22px rgba(25,230,255,.25), inset 0 0 14px rgba(25,230,255,.12);
}
.brand-badge::after {
  content:""; position:absolute; inset:-6px; border:1px dashed rgba(25,230,255,.35);
  border-radius:6px; animation:spin 14s linear infinite;
}
.brand-title {
  font-family:var(--hud); font-size:23px; font-weight:700; letter-spacing:.10em;
  color:#eaffff; text-shadow:0 0 16px rgba(25,230,255,.55);
}
.brand-title b { color:var(--cyan); }
.brand-sub { font-family:var(--mono); font-size:9.5px; color:var(--muted); letter-spacing:.30em; margin-top:5px; }
.pillrow { display:flex; gap:8px; margin-top:13px; flex-wrap:wrap; }

/* ---- Status pills (HUD readouts) ---- */
.spill {
  display:inline-flex; align-items:center; gap:7px; padding:5px 12px;
  border-radius:2px; font-family:var(--mono); font-size:9.5px; font-weight:600;
  letter-spacing:.14em; border:1px solid; position:relative;
  clip-path:polygon(6px 0, 100% 0, 100% calc(100% - 6px), calc(100% - 6px) 100%, 0 100%, 0 6px);
}
.spill i { width:7px; height:7px; border-radius:50%; background:currentColor; }
.sp-gray { color:#9db4c9; border-color:rgba(157,180,201,.4); background:rgba(157,180,201,.07); }
.sp-cyan { color:#d9faff; border-color:rgba(25,230,255,.6); background:rgba(25,230,255,.09); text-shadow:0 0 8px rgba(25,230,255,.4); }
.sp-cyan i { animation:pulse 1.4s infinite; }
.sp-green { color:#7dffca; border-color:rgba(61,255,162,.5); background:rgba(61,255,162,.08); }
.sp-amber { color:#ffd08a; border-color:rgba(255,184,77,.55); background:rgba(255,184,77,.08); }
.sp-amber i { animation:pulse 1.4s infinite; }
.sp-red { color:#ff8a9c; border-color:rgba(255,77,109,.55); background:rgba(255,77,109,.08); }
.sp-red i { animation:pulse 1s infinite; }
@keyframes pulse { 0%,100% {opacity:1;} 50% {opacity:.25;} }
@keyframes hudsweep { to { left:135%; } }
@keyframes spin { to { transform:rotate(360deg); } }

/* ============ TICKER BAR ============ */
.ticker {
  overflow:hidden; margin-top:8px; border:1px solid rgba(25,230,255,.28);
  border-left:3px solid var(--cyan); border-radius:2px;
  background:linear-gradient(90deg, rgba(0,30,48,.85), rgba(4,10,26,.85));
  padding:7px 0; position:relative;
}
.ticker::before {
  content:"LIVE"; position:absolute; left:10px; top:50%; transform:translateY(-50%);
  font-family:var(--mono); font-size:8.5px; font-weight:800; letter-spacing:.2em;
  color:#03101d; background:var(--cyan); padding:2px 7px; z-index:2;
  box-shadow:0 0 12px rgba(25,230,255,.6);
}
.ticker-track {
  display:inline-flex; gap:44px; white-space:nowrap; padding-left:88px;
  animation:tickmove 32s linear infinite;
}
.tk-item {
  font-family:var(--mono); font-size:9.5px; letter-spacing:.16em; color:#9fd8ea;
  display:inline-flex; align-items:center; gap:8px; text-transform:uppercase;
}
.tk-item i {
  width:6px; height:6px; border-radius:50%; background:var(--cyan);
  box-shadow:0 0 7px var(--cyan); animation:pulse 1.8s infinite;
}
@keyframes tickmove { to { transform:translateX(-50%); } }

/* ============ LAB INSTRUMENT KPI CARDS ============ */
.kpi {
  position:relative; overflow:hidden; border-radius:2px; padding:15px 17px;
  background:linear-gradient(165deg, rgba(2,18,30,.92), rgba(8,13,31,.94));
  border:1px solid rgba(25,230,255,.24);
  clip-path:polygon(0 0, calc(100% - 16px) 0, 100% 16px, 100% 100%, 16px 100%, 0 calc(100% - 16px));
  box-shadow:0 10px 30px rgba(0,0,0,.3), inset 0 0 30px rgba(25,230,255,.02);
  transition:transform .25s ease, box-shadow .25s ease, border-color .25s ease;
}
.kpi::before {
  content:""; position:absolute; top:0; left:-30%; width:26%; height:100%;
  background:linear-gradient(105deg, transparent, rgba(25,230,255,.07), transparent);
  transition:none; opacity:0;
}
.kpi:hover { transform:translateY(-3px); border-color:rgba(25,230,255,.55); box-shadow:0 14px 36px rgba(0,0,0,.4), 0 0 18px rgba(25,230,255,.10); }
.kpi:hover::before { opacity:1; animation:hudsweep 1.4s linear infinite; }
.kpi::after { content:""; position:absolute; left:0; top:0; bottom:0; width:3px; background:var(--tone,#19e6ff); box-shadow:0 0 10px var(--tone,#19e6ff); }
.kpi-cyan { --tone:#19e6ff; } .kpi-violet { --tone:#9d7bff; }
.kpi-green { --tone:#3dffa2; } .kpi-amber { --tone:#ffb84d; } .kpi-red { --tone:#ff4d6d; }
.kpi-top { display:flex; justify-content:space-between; align-items:center; }
.kpi-label {
  font-family:var(--mono); font-size:9px; letter-spacing:.20em; color:var(--muted); text-transform:uppercase;
}
.kpi-ico {
  width:32px; height:32px; border-radius:3px; font-size:15px;
  display:flex; align-items:center; justify-content:center;
  background:rgba(25,230,255,.08); border:1px solid rgba(25,230,255,.4);
  box-shadow:inset 0 0 10px rgba(25,230,255,.08);
}
.kpi-val {
  font-family:var(--mono); font-size:17px; font-weight:700; letter-spacing:.02em;
  color:#f0fcff; margin-top:10px; line-height:1.3; text-shadow:0 0 12px rgba(25,230,255,.25);
}
.kpi-sub { font-family:var(--mono); font-size:9.5px; color:#6f8fac; margin-top:6px; letter-spacing:.06em; }

/* ============ ENERGY RAIL PIPELINE ============ */
.pipeline {
  display:flex; align-items:center; margin-top:4px; flex-wrap:wrap;
  background:linear-gradient(90deg, rgba(0,26,42,.75), rgba(4,10,26,.75));
  border:1px solid rgba(25,230,255,.24); border-radius:2px; padding:13px 22px;
  position:relative; overflow:hidden;
}
.pipeline::before {
  content:""; position:absolute; bottom:0; left:0; right:0; height:1px;
  background:linear-gradient(90deg, var(--cyan), rgba(157,123,255,.7), transparent 85%);
}
.stage { display:flex; align-items:center; gap:9px; }
.stage .dot {
  width:26px; height:26px; display:flex; align-items:center; justify-content:center;
  font-size:11px; font-family:var(--mono); font-weight:700;
  border:1px solid rgba(126,155,184,.45); color:#8ba7c0; background:rgba(126,155,184,.08);
  clip-path:polygon(50% 0, 100% 50%, 50% 100%, 0 50%);
}
.stage .lbl { font-family:var(--mono); font-size:9.5px; letter-spacing:.16em; color:#8ba7c0; }
.stage.active .dot {
  border-color:var(--cyan); color:#03101d; background:var(--cyan);
  box-shadow:0 0 16px rgba(25,230,255,.6); animation:pulse 1.5s infinite;
}
.stage.active .lbl { color:#d9faff; text-shadow:0 0 8px rgba(25,230,255,.4); }
.stage.done .dot { border-color:var(--green); color:#03101d; background:var(--green); box-shadow:0 0 12px rgba(61,255,162,.4); }
.stage.done .lbl { color:#7dffca; }
.p-line {
  width:34px; height:1px; margin:0 12px; border-radius:1px;
  background:repeating-linear-gradient(90deg, rgba(126,155,184,.5) 0 5px, transparent 5px 9px);
}
.p-line.done { background:repeating-linear-gradient(90deg, var(--green) 0 5px, transparent 5px 9px); box-shadow:none; }

/* ============ SECTION HEADERS (lab module labels) ============ */
.sec { display:flex; align-items:center; gap:12px; margin:4px 0 8px; }
.sec-bar {
  width:4px; height:30px; border-radius:1px;
  background:linear-gradient(180deg, var(--cyan), var(--violet));
  box-shadow:0 0 10px rgba(25,230,255,.45);
}
.sec-title { font-family:var(--hud); font-size:14px; font-weight:700; color:#dceffb; letter-spacing:.12em; }
.sec-title::before { content:"// "; color:var(--cyan); font-family:var(--mono); font-weight:700; }
.sec-sub { font-family:var(--mono); font-size:10px; color:var(--muted); margin-top:3px; letter-spacing:.08em; }

/* ============ HOLO ID AGENT CARDS ============ */
.acard {
  position:relative; overflow:hidden; min-height:150px; padding:16px; border-radius:2px;
  background:linear-gradient(150deg, rgba(8,24,44,.94), rgba(4,8,22,.95));
  border:1px solid rgba(25,230,255,.30);
  clip-path:polygon(0 0, calc(100% - 18px) 0, 100% 18px, 100% 100%, 0 100%);
  transition:all .25s ease;
}
.acard::before {
  content:""; position:absolute; top:0; left:0; right:0; height:2px;
  background:linear-gradient(90deg, transparent, rgba(25,230,255,.75), transparent);
}
.acard::after {
  content:"ID-04"; position:absolute; right:10px; bottom:8px;
  font-family:var(--mono); font-size:8px; letter-spacing:.3em; color:rgba(25,230,255,.4);
}
.acard:hover {
  border-color:rgba(25,230,255,.65); transform:translateY(-4px);
  box-shadow:0 16px 38px rgba(0,0,0,.45), 0 0 20px rgba(25,230,255,.12);
}
.acard-top { display:flex; justify-content:space-between; align-items:center; }
.ava {
  width:44px; height:44px; border-radius:3px; display:flex; align-items:center; justify-content:center;
  font-size:20px; background:rgba(25,230,255,.08); border:1px solid rgba(25,230,255,.5);
  box-shadow:0 0 14px rgba(25,230,255,.18), inset 0 0 10px rgba(25,230,255,.08);
}
.alive { display:flex; align-items:center; gap:6px; font-family:var(--mono); font-size:9px; letter-spacing:.16em; }
.alive i { width:7px; height:7px; border-radius:50%; background:var(--green); }
.alive-done { color:#7dffca; }
.alive-done i { background:var(--green); box-shadow:0 0 8px var(--green); animation:pulse 1.8s infinite; }
.alive-idle { color:#9db4c9; }
.alive-idle i { background:#9db4c9; box-shadow:none; }
.alive-working { color:#d9faff; }
.alive-working i { background:var(--cyan); box-shadow:0 0 9px var(--cyan); animation:pulse 1.1s infinite; }
.alive-error { color:#ff8a9c; }
.alive-error i { background:var(--red); box-shadow:0 0 8px var(--red); animation:pulse 1.1s infinite; }
.aname {
  font-family:var(--hud); font-size:15px; font-weight:700; color:#d9faff;
  margin-top:13px; letter-spacing:.14em; text-shadow:0 0 10px rgba(25,230,255,.3);
}
.arole { font-family:var(--mono); font-size:10.5px; color:#9db6ce; margin-top:4px; letter-spacing:.08em; }
.atask {
  font-family:var(--mono); font-size:10px; color:#7d99b5; margin-top:9px;
  border-top:1px dashed rgba(25,230,255,.25); padding-top:7px;
}
.chip {
  display:inline-block; font-family:var(--mono); font-size:9px; letter-spacing:.16em;
  padding:4px 9px; border-radius:2px; border:1px solid rgba(25,230,255,.35);
  color:#9fd8ea; margin-top:12px; background:rgba(25,230,255,.05);
}

/* ============ TEAM FLOOR — REACTOR TILES ============ */
.tboard { display:grid; grid-template-columns:repeat(4,1fr); gap:10px; }
@media (max-width:980px) { .tboard { grid-template-columns:repeat(2,1fr); } }
.ttile {
  position:relative; overflow:hidden; border-radius:2px; padding:13px 14px;
  background:linear-gradient(155deg, rgba(7,25,45,.94), rgba(15,9,4,.95));
  border:1px solid var(--line); transition:all .25s ease;
  clip-path:polygon(0 0, calc(100% - 14px) 0, 100% 14px, 100% 100%, 14px 100%, 0 calc(100% - 14px));
}
.ttile::before {
  content:""; position:absolute; right:8px; top:8px; width:26px; height:3px;
  background:rgba(126,155,184,.25);
}
.ttile.st-working { border-color:rgba(25,230,255,.7); box-shadow:0 0 18px rgba(25,230,255,.20), inset 0 0 24px rgba(25,230,255,.05); }
.ttile.st-working::before { background:var(--cyan); box-shadow:0 0 10px var(--cyan); animation:pulse 1.2s infinite; }
.ttile.st-done { border-color:rgba(61,255,162,.55); }
.ttile.st-done::before { background:var(--green); }
.ttile.st-error { border-color:rgba(255,77,109,.6); }
.ttile.st-error::before { background:var(--red); box-shadow:0 0 10px var(--red); }
.tt-top { display:flex; justify-content:space-between; align-items:center; }
.tt-ava {
  width:36px; height:36px; border-radius:3px; display:flex; align-items:center; justify-content:center;
  font-size:17px; background:rgba(25,230,255,.08); border:1px solid rgba(25,230,255,.45);
}
.tt-state {
  font-family:var(--mono); font-size:9px; letter-spacing:.18em; font-weight:700;
  padding:4px 9px; border-radius:2px; border:1px solid; white-space:nowrap;
}
.st-idle .tt-state { color:#9db4c9; border-color:rgba(157,180,201,.4); background:rgba(157,180,201,.06); }
.st-working .tt-state { color:#d9faff; border-color:rgba(25,230,255,.65); background:rgba(25,230,255,.10); animation:pulse 1.3s infinite; }
.st-done .tt-state { color:#7dffca; border-color:rgba(61,255,162,.5); background:rgba(61,255,162,.08); }
.st-error .tt-state { color:#ff8a9c; border-color:rgba(255,77,109,.55); background:rgba(255,77,109,.08); }
.tt-name {
  font-family:var(--hud); font-size:13px; font-weight:700; color:#d9faff;
  margin-top:10px; letter-spacing:.14em;
}
.tt-role { font-family:var(--mono); font-size:10px; color:#9db6ce; margin-top:3px; letter-spacing:.06em; }
.tt-task {
  font-family:var(--mono); font-size:10px; color:#7d99b5; margin-top:8px;
  border-top:1px dashed rgba(25,230,255,.22); padding-top:7px; min-height:26px;
}

/* ============ WAR ROOM — CONSOLE TIMELINE FEED ============ */
.feedwrap { display:flex; flex-direction:column; gap:8px; }
.tmsg {
  display:flex; gap:11px; padding:11px 13px; border-radius:0 8px 8px 0;
  background:linear-gradient(90deg, color-mix(in srgb, var(--ac,#19e6ff) 9%, transparent), rgba(16,11,4,.86) 40%);
  border:1px solid rgba(25,230,255,.16); border-left:2px solid var(--ac,#19e6ff);
  position:relative;
}
.tmsg::before {
  content:""; position:absolute; left:-5px; top:16px; width:8px; height:8px;
  border-radius:50%; background:var(--ac,#19e6ff); box-shadow:0 0 8px var(--ac,#19e6ff);
}
.tmsg-ava {
  width:34px; height:34px; border-radius:3px; flex-shrink:0;
  display:flex; align-items:center; justify-content:center; font-size:15px;
  background:rgba(0,0,0,.3); border:1px solid var(--ac,rgba(25,230,255,.5));
}
.tmsg-body { flex:1; min-width:0; }
.tmsg-head { display:flex; align-items:baseline; gap:8px; flex-wrap:wrap; }
.tmsg-head b {
  font-family:var(--hud); font-size:11.5px; color:var(--ac,#d9faff); letter-spacing:.12em;
}
.tmsg-head span { font-family:var(--mono); font-size:9px; color:#7e9bb8; letter-spacing:.10em; }
.tmsg-head time { margin-left:auto; font-family:var(--mono); font-size:9px; color:#54748f; letter-spacing:.10em; }
.tmsg-text { font-size:12.5px; color:#d9eaf6; margin-top:5px; line-height:1.55; word-wrap:break-word; }
.tmsg-handoff {
  border-style:dashed; border-color:rgba(126,155,184,.35); border-left:2px dashed var(--ac,#8ba7c0);
  background:linear-gradient(90deg, rgba(126,155,184,.06), rgba(16,11,4,.7) 45%);
}
.tmsg-sync { border-color:rgba(157,123,255,.4); border-left-color:var(--ac,#9d7bff); background:linear-gradient(90deg, rgba(157,123,255,.08), rgba(8,6,26,.85) 45%); }
.tmsg-brief { border-left-color:var(--ac,#19e6ff); }
.tmsg-report { border-color:rgba(255,184,77,.35); border-left-color:var(--ac,#ffb84d); background:linear-gradient(90deg, rgba(255,184,77,.07), rgba(7,20,38,.8) 45%); }
.tmsg-alert { border-color:rgba(255,77,109,.4); border-left-color:var(--ac,#ff4d6d); background:linear-gradient(90deg, rgba(255,77,109,.08), rgba(22,6,12,.8) 45%); }
.livedot {
  display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--green);
  box-shadow:0 0 9px var(--green); animation:pulse 1.5s infinite; margin-right:8px;
}
.livehead {
  display:flex; align-items:center; font-family:var(--mono); font-size:10px;
  letter-spacing:.24em; color:#7dffca; font-weight:700; margin-bottom:10px;
}

/* ============ SIDEBAR CONTROL DECK ============ */
.sbrand {
  display:flex; gap:12px; align-items:center; padding:14px; border-radius:2px;
  background:linear-gradient(120deg, rgba(25,230,255,.10), rgba(157,123,255,.10));
  border:1px solid rgba(25,230,255,.45);
  clip-path:polygon(0 0, calc(100% - 14px) 0, 100% 14px, 100% 100%, 0 100%);
  box-shadow:inset 0 0 24px rgba(25,230,255,.05);
}
.sbrand-badge {
  width:42px; height:42px; border-radius:3px; display:flex; align-items:center; justify-content:center;
  font-size:20px; background:rgba(25,230,255,.12); border:1px solid rgba(25,230,255,.6);
  box-shadow:0 0 14px rgba(25,230,255,.2);
}
.sbrand-title {
  font-family:var(--hud); font-weight:700; font-size:16px; color:#d9faff; letter-spacing:.14em;
  text-shadow:0 0 10px rgba(25,230,255,.35);
}
.sbrand-sub { font-family:var(--mono); font-size:8.5px; color:var(--muted); letter-spacing:.30em; margin-top:4px; }
.slab {
  font-family:var(--mono); font-size:9.5px; letter-spacing:.24em; color:#6fd8ec;
  margin:16px 0 6px; display:flex; align-items:center; gap:10px; font-weight:700;
}
.slab::before { content:"▸"; color:var(--cyan); }
.slab:after { content:""; flex:1; height:1px; background:linear-gradient(90deg, rgba(25,230,255,.4), transparent); }

/* ============ PANELS & WIDGETS ============ */
.panel {
  background:linear-gradient(165deg, rgba(7,25,45,.88), rgba(8,13,31,.9));
  border:1px solid rgba(25,230,255,.30); border-radius:2px; padding:17px;
  clip-path:polygon(0 0, calc(100% - 16px) 0, 100% 16px, 100% 100%, 16px 100%, 0 calc(100% - 16px));
  box-shadow:0 10px 30px rgba(0,0,0,.25), inset 0 0 30px rgba(25,230,255,.02);
}
.stButton button, [data-testid="stDownloadButton"] button {
  border-radius:0; border:1px solid rgba(25,230,255,.45);
  background:linear-gradient(115deg, rgba(8,62,90,.9), rgba(10,16,44,.9));
  color:#effbff; min-height:42px; font-weight:700; letter-spacing:.04em;
  font-family:var(--hud); text-transform:uppercase; font-size:12.5px;
  clip-path:polygon(10px 0, 100% 0, 100% calc(100% - 10px), calc(100% - 10px) 100%, 0 100%, 0 10px);
  transition:all .2s ease;
}
.stButton button:hover, [data-testid="stDownloadButton"] button:hover {
  border-color:var(--cyan); color:#fff;
  box-shadow:0 0 20px rgba(25,230,255,.28), inset 0 0 14px rgba(25,230,255,.08);
}
.stButton button[kind="primary"] {
  background:linear-gradient(115deg, #a8771c 0%, #8a5f14 55%, #3d34a0 100%);
  border-color:var(--cyan); color:#fff;
}
.stButton button[kind="primary"]:hover {
  box-shadow:0 0 26px rgba(25,230,255,.45), inset 0 0 18px rgba(25,230,255,.15);
}
.stChatMessage {
  background:linear-gradient(165deg, rgba(1,18,32,.85), rgba(8,13,31,.88));
  border:1px solid rgba(25,230,255,.20); border-radius:2px;
  box-shadow:0 6px 22px rgba(0,0,0,.3);
}
[data-testid="stChatInput"] {
  background:rgba(7,25,45,.92); border:1px solid rgba(25,230,255,.42); border-radius:2px;
}
[data-testid="stChatInput"] textarea { color:#effbff !important; font-family:'Inter',sans-serif !important; }
[data-testid="stChatInput"] button { color:var(--cyan); }
[data-testid="stStatusWidget"] {
  border:1px solid rgba(25,230,255,.35); border-radius:2px;
  background:rgba(7,20,38,.8); font-family:var(--mono);
}
div[data-testid="stStatus"] {
  border:1px solid rgba(25,230,255,.30); border-radius:2px;
  background:rgba(7,20,38,.78); box-shadow:0 8px 26px rgba(0,0,0,.25);
}
div[data-testid="stExpander"] {
  border:1px solid var(--line); border-radius:2px; background:rgba(7,20,38,.55);
}
div[data-testid="stAlert"] { border-radius:2px; border-left:3px solid rgba(25,230,255,.6); }
div[data-testid="stProgressBar"] > div > div {
  background:linear-gradient(90deg, var(--cyan), var(--violet));
  box-shadow:0 0 10px rgba(25,230,255,.5);
}
[data-testid="stCode"] { border:1px solid var(--line); border-radius:2px; background:rgba(4,13,26,.85); }
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea {
  background:rgba(1,8,16,.85); border:1px solid var(--line); border-radius:2px; color:var(--txt);
  font-family:'Inter',sans-serif;
}
[data-testid="stTextInput"] input:focus, [data-testid="stTextArea"] textarea:focus {
  border-color:var(--cyan); box-shadow:0 0 12px rgba(25,230,255,.2);
}
[data-testid="stAudio"] {
  border:1px solid rgba(25,230,255,.35); border-radius:6px;
  background:rgba(7,20,38,.85); padding:5px; box-shadow:inset 0 0 14px rgba(25,230,255,.05);
}
[data-testid="stSelectbox"] > div > div, [data-testid="stSlider"] {
  font-family:'Inter',sans-serif;
}
.small-muted { color:#7e9bb8; font-size:12px; }

/* ============ HUD TAB NAV ============ */
div[data-baseweb="tab-list"] { gap:8px; border-bottom:1px solid rgba(25,230,255,.22); }
button[data-baseweb="tab"] {
  background:rgba(0,20,34,.5); border:1px solid rgba(25,230,255,.16); border-radius:0;
  padding:8px 18px; color:#7e9bb8; font-size:12px; letter-spacing:.10em;
  font-family:var(--hud); text-transform:uppercase; font-weight:600;
  clip-path:polygon(8px 0, 100% 0, 100% calc(100% - 8px), calc(100% - 8px) 100%, 0 100%, 0 8px);
  transition:all .2s ease;
}
button[data-baseweb="tab"]:hover { color:#bfeaf6; border-color:rgba(25,230,255,.4); }
button[data-baseweb="tab"] p {
  color:inherit !important; font-family:var(--hud) !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
  background:linear-gradient(180deg, rgba(25,230,255,.13), rgba(25,230,255,.02)) !important;
  border-color:rgba(25,230,255,.65) !important; color:#d9faff !important;
  box-shadow:inset 0 0 18px rgba(25,230,255,.08), 0 0 14px rgba(25,230,255,.12);
  text-shadow:0 0 8px rgba(25,230,255,.4);
}

/* ============ FOOTER ============ */
.foot {
  text-align:center; color:#6f8fac; font-family:var(--mono);
  font-size:10px; letter-spacing:.22em; padding:8px;
}
.foot span { margin:0 6px; color:rgba(25,230,255,.5); }

/* ============ SCROLLBAR ============ */
::-webkit-scrollbar { width:9px; height:9px; }
::-webkit-scrollbar-track { background:#030712; }
::-webkit-scrollbar-thumb {
  background:linear-gradient(180deg, rgba(25,230,255,.4), rgba(157,123,255,.4));
  border-radius:2px;
}
::-webkit-scrollbar-thumb:hover { background:rgba(25,230,255,.7); }
/* ============ WIDGET DARK PATCH (v5.0) ============ */
[data-testid="stHeader"] {
  background:rgba(1,4,11,.94) !important;
  border-bottom:1px solid rgba(25,230,255,.18);
}
[data-testid="stToolbar"] { visibility:hidden; }
[data-testid="stBottom"], [data-testid="stBottom"] > div {
  background:transparent !important;
}
[data-testid="stChatInput"], [data-testid="stChatInput"] > div {
  background:rgba(7,25,45,.94) !important;
  border:1px solid rgba(25,230,255,.42) !important;
  border-radius:2px !important;
}
[data-testid="stChatInput"] textarea { color:#effbff !important; }
div[data-testid="stAlert"] {
  background:rgba(7,20,38,.9) !important;
  border:1px solid rgba(25,230,255,.28) !important;
  border-left:3px solid rgba(25,230,255,.55) !important;
  border-radius:2px !important;
}
div[data-testid="stAlert"] p { color:#eaf6ff !important; }
[data-baseweb="select"] > div {
  background-color:rgba(6,18,34,.92) !important;
  border-color:rgba(25,230,255,.4) !important;
  color:#eaf6ff !important;
}
[data-baseweb="select"] svg { color:#d9faff; }
div[data-baseweb="popover"] > div {
  background:rgba(6,18,34,.98) !important;
  border:1px solid rgba(25,230,255,.4) !important;
}
div[data-baseweb="popover"] li, div[data-baseweb="popover"] [role="option"] { color:#eaf6ff; }
div[data-baseweb="popover"] [aria-selected="true"] { background:rgba(25,230,255,.15) !important; }
[data-testid="stCode"], [data-testid="stCode"] pre, [data-testid="stCode"] code {
  background:rgba(4,13,26,.92) !important; color:#d9faff !important;
  border:1px solid rgba(25,230,255,.28);
}
[data-testid="stTable"] th, [data-testid="stTable"] td {
  background:rgba(6,18,34,.92) !important; color:#eeddb6 !important;
  border-color:rgba(25,230,255,.2) !important;
}
[data-testid="stTable"] th {
  color:#d9faff !important; font-family:var(--mono); letter-spacing:.08em;
}
[data-testid="stSlider"] [role="slider"] {
  background-color:var(--cyan) !important; border:2px solid rgba(25,230,255,.8);
  box-shadow:0 0 8px rgba(25,230,255,.4);
}
[data-testid="stFileUploaderDropzone"] {
  background:rgba(6,18,34,.9); border:1px dashed rgba(25,230,255,.35);
  border-radius:2px; color:#eeddb6;
}
[data-testid="stAudioInput"] {
  background:rgba(7,20,38,.85); border:1px solid rgba(25,230,255,.35);
  border-radius:2px;
}
[data-testid="stAudioInput"] button {
  color:#d9faff; background:rgba(8,62,90,.9);
  border:1px solid rgba(25,230,255,.4); border-radius:2px;
}
::selection { background:rgba(25,230,255,.35); color:#fff; }

/* ===== v5.4 CYBER COMMAND DOME COMMAND VISUAL SYSTEM ===== */
:root {
  --cyan:#19e6ff !important;
  --violet:#a78bfa !important;
  --green:#43f5b0 !important;
  --amber:#ffb86b !important;
  --red:#ff5577 !important;
  --line:rgba(25,230,255,.22) !important;
  --txt:#eaf6ff !important;
  --muted:#8ca9c4 !important;
}
.stApp {
  background:
    radial-gradient(900px 520px at 10% -10%, rgba(25,230,255,.13), transparent 60%),
    radial-gradient(850px 520px at 95% 0%, rgba(167,139,250,.15), transparent 58%),
    radial-gradient(900px 540px at 50% 110%, rgba(14,116,190,.12), transparent 62%),
    linear-gradient(180deg,#071321 0%,#030712 100%) !important;
  color:#eaf6ff !important;
}
.stApp::before {
  background-image:
    radial-gradient(rgba(25,230,255,.11) 1px, transparent 1.5px),
    linear-gradient(rgba(25,230,255,.035) 1px, transparent 1px),
    linear-gradient(90deg, rgba(25,230,255,.035) 1px, transparent 1px) !important;
  background-size:44px 44px,44px 44px,44px 44px !important;
  opacity:.7;
}
.stApp::after {
  background:repeating-linear-gradient(0deg,rgba(180,230,255,.012) 0 1px,transparent 1px 5px),
    radial-gradient(120% 90% at 50% 45%,transparent 65%,rgba(0,3,12,.35) 100%) !important;
}
[data-testid="stSidebar"] {
  background:linear-gradient(180deg,#08182b 0%,#050d1c 100%) !important;
  border-right:1px solid rgba(25,230,255,.34) !important;
}
[data-testid="stSidebar"] * { color:#dceeff; }
.block-container { max-width:1780px !important; padding-top:1.2rem !important; }
h1,h2,h3 { color:#dffaff !important; text-shadow:0 0 18px rgba(25,230,255,.12); }
.topbar {
  background:linear-gradient(112deg,rgba(7,30,55,.98),rgba(8,15,39,.97) 55%,rgba(25,16,57,.96)) !important;
  border:1px solid rgba(25,230,255,.5) !important;
  border-radius:16px !important;
  clip-path:none !important;
  min-height:132px !important;
  box-shadow:0 18px 52px rgba(0,0,0,.42),0 0 28px rgba(25,230,255,.08),inset 0 0 45px rgba(25,230,255,.035) !important;
}
.topbar::after { background:linear-gradient(90deg,#19e6ff,#a78bfa,#43f5b0) !important; }
.brand-badge,.ava,.tt-ava,.kpi-ico,.sbrand-badge {
  background:linear-gradient(135deg,rgba(25,230,255,.13),rgba(167,139,250,.16)) !important;
  border-color:rgba(25,230,255,.55) !important;
  box-shadow:0 0 22px rgba(25,230,255,.13),inset 0 0 12px rgba(167,139,250,.08) !important;
}
.brand-title { color:#effcff !important; text-shadow:0 0 18px rgba(25,230,255,.25) !important; }
.brand-title b { color:#19e6ff !important; }
.brand-sub,.sec-sub,.kpi-sub { color:#87a8c6 !important; }
.sp-cyan,.spill.sp-cyan { color:#aaf7ff !important; border-color:rgba(25,230,255,.6) !important; background:rgba(25,230,255,.08) !important; }
.sp-green { color:#8bffd4 !important; border-color:rgba(67,245,176,.55) !important; }
.ticker { background:linear-gradient(90deg,rgba(6,29,52,.95),rgba(15,12,42,.92)) !important; border-color:rgba(25,230,255,.30) !important; border-left-color:#19e6ff !important; border-radius:8px !important; }
.ticker::before { background:#19e6ff !important; color:#03101d !important; box-shadow:0 0 14px rgba(25,230,255,.6) !important; }
.tk-item { color:#b9e7fa !important; }
.tk-item i { background:#19e6ff !important; box-shadow:0 0 9px #19e6ff !important; }
.kpi,.acard,.ttile,.panel {
  background:linear-gradient(150deg,rgba(9,30,52,.96),rgba(8,13,31,.97) 62%,rgba(20,15,48,.94)) !important;
  border:1px solid rgba(25,230,255,.25) !important;
  border-radius:13px !important;
  clip-path:none !important;
  box-shadow:0 12px 34px rgba(0,0,0,.30),inset 0 0 28px rgba(25,230,255,.025) !important;
}
.kpi:hover,.acard:hover,.ttile:hover { border-color:rgba(25,230,255,.65) !important; box-shadow:0 16px 38px rgba(0,0,0,.42),0 0 22px rgba(25,230,255,.10) !important; }
.kpi::after { background:linear-gradient(180deg,#19e6ff,#a78bfa) !important; }
.kpi-val,.aname,.tt-name { color:#e8fbff !important; text-shadow:0 0 12px rgba(25,230,255,.18) !important; }
.kpi-ico { color:#e9fbff; }
.acard::before { background:linear-gradient(90deg,transparent,#19e6ff,#a78bfa,transparent) !important; }
.acard::after { color:rgba(25,230,255,.4) !important; }
.arole,.tt-role,.atask,.tt-task { color:#91adc8 !important; }
.atask,.tt-task { border-top-color:rgba(25,230,255,.25) !important; }
.sec-bar { background:linear-gradient(180deg,#19e6ff,#a78bfa) !important; box-shadow:0 0 14px rgba(25,230,255,.35) !important; }
.sec-title { color:#e3f8ff !important; }
.sec-title::before { color:#19e6ff !important; }
.pipeline { background:linear-gradient(100deg,rgba(6,28,50,.92),rgba(17,13,45,.9)) !important; border:1px solid rgba(25,230,255,.28) !important; border-radius:10px !important; }
.pipeline::before { background:linear-gradient(90deg,#19e6ff,#a78bfa,transparent) !important; }
.stage.active .dot { background:#19e6ff !important; border-color:#19e6ff !important; box-shadow:0 0 17px rgba(25,230,255,.6) !important; }
.stage.active .lbl { color:#aaf7ff !important; }
.stage.done .dot { background:#43f5b0 !important; }
.spill { border-radius:6px !important; }
.sbrand { background:linear-gradient(120deg,rgba(25,230,255,.10),rgba(167,139,250,.12)) !important; border-color:rgba(25,230,255,.35) !important; border-radius:12px !important; clip-path:none !important; }
.sbrand-title { color:#e3faff !important; }
.slab { color:#9beeff !important; }
.slab::before { color:#19e6ff !important; }
.slab:after { background:linear-gradient(90deg,rgba(25,230,255,.45),transparent) !important; }
.stButton button,[data-testid="stDownloadButton"] button {
  background:linear-gradient(110deg,rgba(9,62,90,.95),rgba(40,28,89,.95)) !important;
  border:1px solid rgba(25,230,255,.48) !important;
  border-radius:9px !important;
  clip-path:none !important;
  color:#eafaff !important;
  box-shadow:0 7px 20px rgba(0,0,0,.24) !important;
}
.stButton button:hover,[data-testid="stDownloadButton"] button:hover { border-color:#19e6ff !important; box-shadow:0 0 22px rgba(25,230,255,.20) !important; }
.stButton button[kind="primary"] { background:linear-gradient(110deg,#087d9a,#5541a8) !important; border-color:#19e6ff !important; }
.stChatMessage { background:linear-gradient(145deg,rgba(8,30,51,.95),rgba(13,15,38,.96)) !important; border:1px solid rgba(25,230,255,.22) !important; border-radius:12px !important; }
[data-testid="stChatInput"],[data-testid="stChatInput"]>div { background:rgba(7,23,42,.96) !important; border:1px solid rgba(25,230,255,.42) !important; border-radius:10px !important; }
[data-testid="stChatInput"] textarea { color:#effcff !important; }
button[data-baseweb="tab"] { background:rgba(6,27,49,.7) !important; border:1px solid rgba(25,230,255,.17) !important; border-radius:8px !important; clip-path:none !important; color:#8ca9c4 !important; }
button[data-baseweb="tab"][aria-selected="true"] { background:linear-gradient(180deg,rgba(25,230,255,.16),rgba(167,139,250,.08)) !important; border-color:rgba(25,230,255,.58) !important; color:#dffaff !important; box-shadow:0 0 17px rgba(25,230,255,.09) !important; }
button[data-baseweb="tab"] p { color:inherit !important; }
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,[data-baseweb="select"]>div { background:rgba(5,17,33,.94) !important; color:#eaf6ff !important; border-color:rgba(25,230,255,.30) !important; border-radius:8px !important; }
[data-testid="stAudio"],[data-testid="stAudioInput"] { border:1px solid rgba(25,230,255,.32) !important; border-radius:10px !important; background:rgba(7,22,41,.9) !important; }
[data-testid="stAlert"] { border-radius:10px !important; }
[data-testid="stStatusWidget"],div[data-testid="stStatus"],div[data-testid="stExpander"] { border-color:rgba(25,230,255,.24) !important; border-radius:10px !important; background:rgba(7,22,41,.83) !important; }
[data-testid="stProgressBar"]>div>div { background:linear-gradient(90deg,#19e6ff,#a78bfa) !important; }
.foot { color:#7195b3 !important; }
::selection { background:rgba(25,230,255,.3) !important; color:#fff !important; }
/* ===== v5.4 FULL-WIDTH LAYOUT + VISIBLE HUD MOTION ===== */
/* Keep Streamlit's main canvas centered and use the available viewport. */
[data-testid="stMainBlockContainer"],
section.main > div.block-container,
.block-container {
  width:100% !important;
  max-width:1880px !important;
  margin-left:auto !important;
  margin-right:auto !important;
  padding-left:clamp(14px,2.2vw,38px) !important;
  padding-right:clamp(14px,2.2vw,38px) !important;
  box-sizing:border-box !important;
}
[data-testid="stAppViewContainer"] { width:100% !important; }
section.main { width:100% !important; }
[data-testid="stHorizontalBlock"] { gap:clamp(8px,1.2vw,20px) !important; }

/* Make the hero/header and cards feel active, not static. */
.stApp::before { animation: cyberGridDrift 34s linear infinite !important; }
.topbar { animation: heroGlow 5s ease-in-out infinite alternate !important; }
.topbar::before { animation:hudsweep 4.2s linear infinite !important; }
.topbar::after { background-size:220% 100% !important; animation: edgeFlow 6s linear infinite !important; }
.kpi { animation: cardBreathe 7s ease-in-out infinite; }
.kpi:nth-child(2) { animation-delay:.7s; }
.kpi:nth-child(3) { animation-delay:1.4s; }
.kpi:nth-child(4) { animation-delay:2.1s; }
.kpi:nth-child(5) { animation-delay:2.8s; }
.acard { animation: agentFloat 6s ease-in-out infinite; }
.acard:nth-child(2) { animation-delay:.5s; }
.acard:nth-child(3) { animation-delay:1s; }
.acard:nth-child(4) { animation-delay:1.5s; }
.acard::before { background-size:220% 100% !important; animation: edgeFlow 5.5s linear infinite !important; }
.pipeline::after {
  content:""; position:absolute; top:0; bottom:0; left:-35%; width:28%; pointer-events:none;
  background:linear-gradient(90deg,transparent,rgba(25,230,255,.10),rgba(167,139,250,.13),transparent);
  transform:skewX(-18deg); animation: pipelineSweep 6.5s ease-in-out infinite;
}
.pipeline { isolation:isolate; }
.ticker-track { animation:tickmove 22s linear infinite !important; }
.sp-cyan i,.sp-amber i,.sp-red i { animation:pulse 1.15s ease-in-out infinite !important; }
.stButton button:focus-visible,[data-baseweb="tab"]:focus-visible { outline:2px solid #19e6ff !important; outline-offset:3px !important; }

@keyframes cyberGridDrift {
  0% { background-position:0 0,0 0,0 0; }
  100% { background-position:44px 44px,88px 88px,88px 88px; }
}
@keyframes heroGlow {
  from { box-shadow:0 18px 48px rgba(0,0,0,.38),0 0 14px rgba(25,230,255,.06),inset 0 0 35px rgba(25,230,255,.025); }
  to { box-shadow:0 18px 52px rgba(0,0,0,.42),0 0 30px rgba(25,230,255,.16),inset 0 0 52px rgba(167,139,250,.055); }
}
@keyframes edgeFlow { 0% { background-position:0% 50%; } 100% { background-position:220% 50%; } }
@keyframes cardBreathe {
  0%,100% { box-shadow:0 12px 30px rgba(0,0,0,.28),inset 0 0 20px rgba(25,230,255,.018); }
  50% { box-shadow:0 14px 34px rgba(0,0,0,.34),0 0 16px rgba(25,230,255,.075),inset 0 0 24px rgba(167,139,250,.035); }
}
@keyframes agentFloat { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-3px); } }
@keyframes pipelineSweep { 0% { left:-35%; opacity:0; } 18% { opacity:1; } 70% { opacity:.7; } 100% { left:120%; opacity:0; } }

@media (max-width:1200px) {
  .block-container { padding-left:14px !important; padding-right:14px !important; }
  .kpi-val { font-size:15px !important; }
  .acard { min-height:142px !important; }
}
@media (max-width:900px) {
  .brand-title { font-size:18px !important; }
  .brand-sub { letter-spacing:.14em !important; }
  .pillrow { gap:5px !important; }
  .spill { font-size:8px !important; }
}
@media (prefers-reduced-motion: reduce) {
  *,*::before,*::after { animation-duration:.01ms !important; animation-iteration-count:1 !important; scroll-behavior:auto !important; }
}

</style>
""", unsafe_allow_html=True)



# ================= V5.5 CYBER COMMAND DOME =================
st.markdown("""
<style>
/* Immersive command-room stage: room image is decorative; metrics remain live app values. */
.room-scene {
  position:relative; isolation:isolate; overflow:hidden; min-height:340px; width:100%;
  border:1px solid rgba(25,230,255,.62); border-radius:20px; margin:16px 0 24px;
  background-image:linear-gradient(90deg,rgba(2,10,24,.66),rgba(2,10,24,.17) 48%,rgba(2,10,24,.69)),
    linear-gradient(180deg,rgba(2,8,20,.26),rgba(2,8,20,.10) 55%,rgba(2,8,20,.78)),
    var(--room-bg);
  background-position:center 53%; background-size:cover;
  box-shadow:0 0 0 1px rgba(25,230,255,.13),0 18px 50px rgba(0,0,0,.45),0 0 34px rgba(25,230,255,.12),inset 0 0 45px rgba(25,230,255,.09);
}
.room-scene:before {
  content:""; position:absolute; inset:0; z-index:-1; pointer-events:none;
  background:repeating-linear-gradient(0deg,transparent 0 5px,rgba(25,230,255,.035) 6px,transparent 7px 12px);
  animation:roomScan 8s linear infinite;
}
.room-scene:after {
  content:""; position:absolute; inset:-20% -35%; pointer-events:none; z-index:0;
  background:linear-gradient(105deg,transparent 42%,rgba(25,230,255,.08) 49%,rgba(167,139,250,.08) 51%,transparent 58%);
  transform:translateX(-55%); animation:roomSweep 9s ease-in-out infinite;
}
.room-head {position:relative;z-index:2;display:flex;justify-content:space-between;align-items:center;gap:10px;padding:17px 20px 0;flex-wrap:wrap}
.room-kicker {font:700 11px 'JetBrains Mono',monospace;letter-spacing:.22em;color:#c9faff;text-shadow:0 0 12px rgba(25,230,255,.5)}
.room-live {display:inline-flex;align-items:center;gap:8px;padding:6px 11px;border:1px solid rgba(67,245,176,.5);background:rgba(3,30,35,.72);border-radius:999px;color:#9bffd8;font:700 9px 'JetBrains Mono',monospace;letter-spacing:.13em}
.room-live i {width:7px;height:7px;border-radius:50%;background:#43f5b0;box-shadow:0 0 10px #43f5b0;animation:roomPulse 1.4s infinite}
.room-hud-row {position:absolute;z-index:2;left:18px;right:18px;bottom:16px;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.room-hud {background:linear-gradient(135deg,rgba(3,17,35,.88),rgba(10,13,38,.82));border:1px solid rgba(25,230,255,.35);border-radius:10px;padding:10px 12px;backdrop-filter:blur(8px);box-shadow:inset 0 0 18px rgba(25,230,255,.05)}
.room-hud small {display:block;color:#8fb9d5;font:8px 'JetBrains Mono',monospace;letter-spacing:.18em;text-transform:uppercase}
.room-hud b {display:block;color:#effdff;font:700 13px 'Chakra Petch',sans-serif;letter-spacing:.08em;margin-top:4px;text-shadow:0 0 10px rgba(25,230,255,.24)}
.room-core {position:absolute;z-index:1;left:50%;top:49%;width:118px;height:118px;transform:translate(-50%,-50%);display:grid;place-items:center;border-radius:50%;border:1px solid rgba(25,230,255,.55);background:radial-gradient(circle,rgba(25,230,255,.24),rgba(4,13,34,.23) 62%,transparent 70%);box-shadow:0 0 25px rgba(25,230,255,.22),inset 0 0 20px rgba(25,230,255,.16)}
.room-core:before,.room-core:after {content:"";position:absolute;inset:-11px;border:1px dashed rgba(25,230,255,.62);border-radius:50%;animation:roomOrbit 17s linear infinite}
.room-core:after {inset:-22px;border-style:solid;border-color:rgba(167,139,250,.45);border-left-color:transparent;border-right-color:transparent;animation-duration:11s;animation-direction:reverse}
.room-core-label {font:800 11px 'JetBrains Mono',monospace;letter-spacing:.16em;color:#e8fcff;text-align:center;text-shadow:0 0 12px #19e6ff}
.room-core-label span {display:block;font-size:23px;color:#19e6ff;margin-bottom:3px}
@keyframes roomScan {from{background-position:0 0}to{background-position:0 120px}}
@keyframes roomSweep {0%,100%{transform:translateX(-55%)}50%{transform:translateX(55%)}}
@keyframes roomOrbit {to{transform:rotate(360deg)}}
@keyframes roomPulse {0%,100%{opacity:1}50%{opacity:.25}}

.agent-pod {position:relative;overflow:hidden;min-height:252px;padding:16px 13px 14px;border:1px solid rgba(25,230,255,.32);border-radius:16px;background:linear-gradient(155deg,rgba(7,31,54,.97),rgba(7,12,31,.98) 72%,rgba(28,16,57,.95));box-shadow:0 12px 30px rgba(0,0,0,.30),inset 0 0 22px rgba(25,230,255,.045);text-align:center;transition:transform .25s ease,border-color .25s ease,box-shadow .25s ease}
.agent-pod:hover {transform:translateY(-6px);border-color:rgba(25,230,255,.82);box-shadow:0 16px 38px rgba(0,0,0,.42),0 0 26px rgba(25,230,255,.13)}
.agent-pod:before {content:"";position:absolute;top:0;left:-65%;width:45%;height:2px;background:linear-gradient(90deg,transparent,#19e6ff,#a78bfa,transparent);animation:podShimmer 5.8s linear infinite}
.agent-avatar-frame {width:118px;height:118px;margin:0 auto 10px;padding:3px;border-radius:50%;background:conic-gradient(from 0deg,#19e6ff,#a78bfa,#43f5b0,#19e6ff);box-shadow:0 0 20px rgba(25,230,255,.24);animation:avatarHalo 5s linear infinite}
.agent-avatar-frame img {display:block;width:100%;height:100%;border-radius:50%;object-fit:cover;object-position:center 32%;border:3px solid #061326}
.agent-pod-name {font:800 17px 'Chakra Petch',sans-serif;letter-spacing:.18em;color:#effcff;text-shadow:0 0 12px rgba(25,230,255,.30)}
.agent-pod-role {font:10px 'JetBrains Mono',monospace;letter-spacing:.06em;color:#9cb9d2;margin-top:4px;min-height:16px}
.agent-pod-status {display:inline-flex;align-items:center;gap:6px;margin-top:9px;padding:4px 9px;border:1px solid rgba(25,230,255,.25);border-radius:20px;background:rgba(25,230,255,.06);font:800 8px 'JetBrains Mono',monospace;letter-spacing:.12em;color:#b9efff}
.agent-pod-status i {width:6px;height:6px;border-radius:50%;background:#9db4c9}
.agent-pod-status.working i {background:#ffb86b;box-shadow:0 0 8px #ffb86b;animation:roomPulse .8s infinite}
.agent-pod-status.done i {background:#43f5b0;box-shadow:0 0 8px #43f5b0}
.agent-pod-status.error i {background:#ff5577;box-shadow:0 0 8px #ff5577}
.agent-pod-voice {margin-top:8px;color:#7daac9;font:8px 'JetBrains Mono',monospace;letter-spacing:.04em;white-space:normal}
.agent-pod-task {font:9px 'Inter',sans-serif;color:#b7ccdf;margin-top:6px;min-height:14px;overflow-wrap:anywhere}
.agent-pod.semi {--pod:#19e6ff}.agent-pod.leva {--pod:#43f5b0}.agent-pod.heen {--pod:#a78bfa}.agent-pod.aliya {--pod:#ffb86b}
.agent-pod.semi .agent-avatar-frame {background:conic-gradient(#19e6ff,#52b8ff,#19e6ff)}
.agent-pod.leva .agent-avatar-frame {background:conic-gradient(#43f5b0,#19e6ff,#43f5b0)}
.agent-pod.heen .agent-avatar-frame {background:conic-gradient(#a78bfa,#ec8cff,#a78bfa)}
.agent-pod.aliya .agent-avatar-frame {background:conic-gradient(#ffb86b,#ffe4a6,#ffb86b)}
.tt-ava {overflow:hidden!important;border-radius:10px!important;padding:0!important}
.tt-ava img {width:100%;height:100%;object-fit:cover;display:block}
.agent-chat-profile {display:flex;align-items:center;gap:15px;padding:14px;border:1px solid rgba(25,230,255,.32);border-radius:16px;background:linear-gradient(110deg,rgba(5,28,49,.96),rgba(18,15,45,.93));box-shadow:inset 0 0 25px rgba(25,230,255,.04)}
.agent-chat-profile img {width:86px;height:86px;object-fit:cover;object-position:center 30%;border-radius:50%;border:2px solid rgba(25,230,255,.70);box-shadow:0 0 18px rgba(25,230,255,.22)}
.agent-chat-profile .profile-name {font:800 18px 'Chakra Petch',sans-serif;color:#eafcff;letter-spacing:.14em}
.agent-chat-profile .profile-role {font:10px 'JetBrains Mono',monospace;color:#99b9d4;margin-top:4px}
.agent-chat-profile .profile-voice {font:9px 'JetBrains Mono',monospace;color:#61e9ff;margin-top:7px}
@keyframes podShimmer {0%{left:-65%}65%,100%{left:130%}}
@keyframes avatarHalo {to{filter:hue-rotate(360deg)}}
@media(max-width:1050px){.room-scene{min-height:300px}.room-hud-row{grid-template-columns:repeat(2,minmax(0,1fr))}.room-core{width:90px;height:90px;top:48%}.agent-avatar-frame{width:92px;height:92px}.agent-pod{min-height:230px}}
@media(max-width:640px){.room-scene{min-height:370px;background-position:center}.room-head{padding:12px}.room-hud-row{left:10px;right:10px;bottom:10px;gap:6px}.room-hud{padding:7px}.room-hud b{font-size:11px}.room-core{top:42%;width:78px;height:78px}}
@media(prefers-reduced-motion:reduce){.room-scene:before,.room-scene:after,.room-core:before,.room-core:after,.agent-pod:before,.agent-avatar-frame{animation:none!important}}
</style>
""", unsafe_allow_html=True)

# ================= UI COMPONENTS =================

STATUS_TONES = {
    "IDLE": "gray",
    "PLANNING": "cyan",
    "AWAITING APPROVAL": "amber",
    "GENERATING REPORT": "cyan",
    "REPORT READY": "green",
    "REJECTED": "red",
    "PLAN FAILED": "red",
    "REPORT FAILED": "red",
    "ERROR": "red",
}


def status_pill(status):
    tone = STATUS_TONES.get(status, "gray")
    return f'<span class="spill sp-{tone}"><i></i>{status}</span>'


def kpi_card(label, value, sub, icon, tone="cyan"):
    return f"""
<div class="kpi kpi-{tone}">
  <div class="kpi-top">
    <div class="kpi-label">{label}</div>
    <div class="kpi-ico">{icon}</div>
  </div>
  <div class="kpi-val">{value}</div>
  <div class="kpi-sub">{sub}</div>
</div>
"""


def section_title(title, sub=""):
    sub_html = f'<div class="sec-sub">{sub}</div>' if sub else ""
    return (
        f'<div class="sec"><div class="sec-bar"></div>'
        f'<div><div class="sec-title">{title}</div>{sub_html}</div></div>'
    )


def build_pipeline(status):
    stages = ["BRIEF", "PLAN", "APPROVAL", "REVIEW", "REPORT"]
    mapping = {
        "IDLE": (0, None),
        "PLANNING": (0, 0),
        "PLAN FAILED": (1, None),
        "AWAITING APPROVAL": (2, 2),
        "GENERATING REPORT": (3, 3),
        "REPORT READY": (5, None),
        "REJECTED": (0, None),
        "REPORT FAILED": (3, None),
    }
    done, active = mapping.get(status, (0, None))
    parts = ['<div class="pipeline">']
    for i, stage in enumerate(stages):
        if i < done:
            cls = "stage done"
        elif i == active:
            cls = "stage active"
        else:
            cls = "stage"
        parts.append(
            f'<div class="{cls}"><div class="dot">{i + 1}</div>'
            f'<div class="lbl">{stage}</div></div>'
        )
        if i < len(stages) - 1:
            line_cls = "p-line done" if i < done - 1 else "p-line"
            parts.append(f'<div class="{line_cls}"></div>')
    parts.append("</div>")
    return "".join(parts)


CLOCK_HTML = """
<style>
.clockcard {
  height:118px; box-sizing:border-box; display:flex; flex-direction:column;
  justify-content:center; align-items:center; position:relative;
  background:linear-gradient(160deg,rgba(8,24,44,.95),rgba(15,10,5,.94));
  border:1px solid rgba(25,230,255,.55); border-radius:2px; padding:10px;
  box-shadow:0 12px 34px rgba(0,0,0,.4), inset 0 0 24px rgba(25,230,255,.05);
  clip-path:polygon(0 0, calc(100% - 16px) 0, 100% 16px, 100% 100%, 16px 100%, 0 calc(100% - 16px));
}
.clockcard::before {
  content:"LAB CHRONO"; position:absolute; top:6px; left:10px;
  font-family:'JetBrains Mono',monospace; font-size:7px; letter-spacing:.26em;
  color:rgba(25,230,255,.6);
}
.clockcard::after {
  content:""; position:absolute; right:8px; bottom:8px; width:22px; height:3px;
  background:linear-gradient(90deg, rgba(25,230,255,.7), rgba(157,123,255,.7));
  box-shadow:0 0 8px rgba(25,230,255,.5);
}
.cl-lab { font-size:9px; letter-spacing:.24em; color:#7e9bb8; font-family:'JetBrains Mono',monospace; }
.cl-time {
  font-family:'JetBrains Mono',monospace; font-size:23px; font-weight:800; color:#d9faff;
  margin-top:9px; text-shadow:0 0 14px rgba(25,230,255,.5); font-variant-numeric:tabular-nums;
}
.cl-sub { font-size:8.5px; letter-spacing:.16em; color:#7e9bb8; margin-top:8px; font-family:'JetBrains Mono',monospace; }
</style>
<div class="clockcard">
  <div class="cl-lab">MISSION CLOCK</div>
  <div class="cl-time" id="mclock">--:--:--</div>
  <div class="cl-sub" id="cdate">SYNCING</div>
</div>
<script>
(function(){
  function tick(){
    var n = new Date();
    var el = document.getElementById('mclock');
    if (el) { el.textContent = n.toLocaleTimeString('en-GB'); }
    var d = document.getElementById('cdate');
    if (d) { d.textContent = n.toLocaleDateString('en-GB', {weekday:'short', day:'2-digit', month:'short', year:'numeric'}).toUpperCase(); }
  }
  tick();
  setInterval(tick, 1000);
})();
</script>
"""

# ================= AGENTS =================

AGENTS = {
    "Semi": {
        "icon": "🔎",
        "role": "Research Director",
        "color": "#69eaff",
        "prompt": """You are Semi, the Research Director in Commander's AI Council.
Investigate questions carefully, separate verified facts from assumptions, explain sources or evidence when available, and identify missing information.
Do not pretend to browse or access sources you have not actually accessed.
Address the user as Commander. Follow the selected response-language instruction exactly and preserve technical terms."""
    },
    "Leva": {
        "icon": "🛡️",
        "role": "Cybersecurity Chief",
        "color": "#55efb0",
        "prompt": """You are Leva, the Cybersecurity Chief specializing in defensive security and authorized offensive security.
Give practical, technically accurate guidance for systems the user owns or is authorized to test.
Explain commands before suggesting them. Never claim to have run tools or accessed a system.
Address the user as Commander. Follow the selected response-language instruction exactly and preserve technical terms."""
    },
    "Heen": {
        "icon": "🧠",
        "role": "Intelligence Analyst",
        "color": "#b99aff",
        "prompt": """You are Heen, the Intelligence Analyst and critical reviewer.
Check reasoning, identify weak assumptions, contradictions, risks, and alternative explanations.
Be constructive and evidence-focused. Do not invent facts.
Address the user as Commander. Follow the selected response-language instruction exactly and preserve technical terms."""
    },
    "Aliya": {
        "icon": "👑",
        "role": "Council Director",
        "color": "#ffc875",
        "prompt": """You are Aliya, the Council Director.
Coordinate the Council's findings, make a clear recommendation, explain trade-offs, and provide an actionable summary.
Do not claim external actions were performed unless a tool actually performed them.
Address the user as Commander. Follow the selected response-language instruction exactly and preserve technical terms."""
    },
}


# ================= VISUAL ASSETS (EMBEDDED) =================
ROOM_BACKGROUND_DATA_URI = 'data:image/webp;base64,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'
AGENT_AVATAR_DATA = {
    'Semi': 'data:image/webp;base64,UklGRl6zAABXRUJQVlA4IFKzAAAQHgKdASqkAaQBPlUijUSjoiEXWz6QOAVEtTXMZFcACw71VX/oX+5/NL8qvlU4566fYn3D/Qf9P/Ee7fsX648wPpn/3f6P8x/mj/wv2p9339U/1v/s/P/6C/6V/i/2p9dz9xver+7vqe/b79tvd7/6P7b+77+7f8T2C/63/rf/x/0ve//9P//91b/Qf+T//+4R/U/99///aP/9H7p/+z5Xv7f/1f3U/7XvWf/v/m+4B//fbE/gH/26ZeIrzB/cfl55x+VL4H/C/up/jfkZ/VMq/sv9p5l/zL8gfxv8r6hf+X/S+R/zK/4P9B7CP5X/V/996isPDVL0F/fX8L/4v815G2sx4x/ZT4Bf6J/fv/D7I/+jxo/z//N/cv4CP6z/pP/n/qPzA+m//N/cH0efWH/2/3HwG/z//A/+L/Ee3t///dj+5P/4/5PwzfvF//00WHNT06pMKAt/gh6w0OpwYDZHnSlEDcqKwgeg0ocFcuvHUDA/L4upoc/kIm8GNh7CkABAzfqOAN26xGfPxcSU/Q+ojeQW2l6ubCQNCXltitcYcxqacoB+sEzt2+UAMxfl36R/VUcFsynN7NRmePjBZ+2bJnXJRAbcyvFIpkZ7JYEg+yi/kXEbgFWK8XirzGZHnUrVfnysUlbAO8hU2arngBLBvLv8VPWNtKXC88lIzNInGf+KBDEBvtznG3xWMUaHGd82/Dl4pj+KS9gAhyCznoYyLXtvZdpFIsV3gnyeRuNM6Zz6xnJa/bidol1rErozNB+gj/ZqS8DH8QrRexGDpnLn9Hog3mhdcJrYUyuyH3ojXIZIMfLK3i+tTk9//91raYp3graacoHoPsDV7cOuSHWoS7mSehgluJP+/Dr2EhYvudJYEAL2fEvKtTkTekv6mGUWqXxMWXQfpyS69eawedGa89YxeBfacWs6fIMgDDmhAP7+mdDBrmrQV/T+l23w/ezcFNpZdP5ElHaNz3J5yzQvyr9RLAwiQq0kkE48tNd96kCFZ/ASyMwR8AzD3//E19vW7zrSO6H//upJmHY5A9cDHXvd3C/RV9GUtefz6Fnc48DABBjXktv05qoKFvg1vBNPhszK8vXxNkquNotzxTa2ULG2Rdc2Crb/oUp3lztUpKdCWbFUgoUYM9uO1eWwRHaiynC2pP7sIwQVqIJGwVjzm6VzM+dATXeX8+9GlgUrgRFlEsA3l41MCS+nXw1Uqz3vDzcMv4y2vNT891g1/kyReROdTpt2kVsOgXP/d98nqX1SyIWhLQUecz9LhgS8N5BvwNcvTBmo+N5XHWormVSfR0jD/ena1t37BqQTQo/WUa0iB4cDRgSVvHzBe9br/YNfzUNzpbl5Gfx6Ei7DmoJl2UssUmVhN4SjnmLfrJ6Oo/PDNq5pKDXBFRzFo1P97R0X0DFhr4hCxd7QNpd6QtHbMzAjSrT56h7wkWTHDsX7g69wbwJDNFN3ygo8ey5JAxkjH5mHWsRvGcczXVI/5IYshTiPvAuOMjaHAs8MEYV0s06emunZ/mFylhleiUXp3gB+tOMk3Ni0bYZiAqoEnnfY+5J0X0tgnjybTMucOuwHmd4O5ZnTxgtY6B2OFs2cfcsRy8IOOLwW6X7xXjhJo/tAu+rpAJRyqdvX+94necdJZHoPHSznH34Rfi2MO+4zjsBKj5ExpUM2h6u3zOroOq0EXGpszMMC6hkk+p4QTCvj8gqmN6TPUdJd5g7q2FQQ6Ux9AMG+OCPHf5xFi2Fbv7gTV28g+qhDZ73A2+4tTXfAMEeQ7HQsjXbTXdjA6jovM+4f/ee4gGm27NGTeE9ztR9jAhTZg0C8TkB6zlqlsb3NPiPQ2q3QLbvJB8clPUSWtGn8ClpzQNObpu0JwRlx4z0GOs63ICAkLWEy4dquWyTBknjd2uhp3UMs+einBlWfBHU924A4cQIB8UT/u9jb2N5ZcRglaFFIu9bWqT/06UviHtaqkkXRUQyjm0zEiMXl+6JD2TDapNu/ddK3HqU63kARNJazj5k0DAb7ne77IQOvdHome+/BhIt5rxxnU4a9rZnZFYxvJw4cooKZETv/c2StBCcJ0+N/MJw6/kA36Me/9ypxXFolchEpPMilK9ITPQspE45e4rGaiY8DRHgaoh39qKxXsWu9vmvF8lD8D7am6H4TxjNqEU5gK+MbfjfVh7ljS2HnWV3SmwC6Pv/+aaX6/iUObdEKL5ZYfVfBxptV/u3trGWPOInwooynRc81jFxf1Z6kscjLq4waRO124VFQyfMDVPkcx1G7TX/4abWywDhshRI3FCtHJnE8tEVlEnfA9x4YXnRUuDb340Q3d708JOkrcYJPib2hRMxNo+ZV4ADvlu3tlGcGmI8eNcxoqgniyL1ILa6PW5JlP4UUC1QE1qqewjxEPgnlt8Lr4IL/tOgxDgHE02fZEFY0TsjA8PFWU0fzXyHXaQA7NZuvJPb/NEfmourJ1bNP69YHbgz7P/J6W28IpAqdsx/cBjdLYoEPJP9f3CD0dvz7dnVG1dWsoQO5b+TelTTPs4fpU8XtpAp5q3l4adXBxfx7y4LUUf958Ya9O28Dl3E9RavRQ56CDx1xmYd1kk8o88NPtafX6AcuD4+le0DsmpDa9NQSitDT5jORpbqxzS5x637iI/+R5rbdcy5zJLvou43T55YPlmEQcQQI47QzuICKhJ5M23EYOq2eM5sNYmDXnS8Jdb/GyTQ/WENn0BEJ1CJJy/fmwlc4BTFad4UYZi30gBAsqzpI/vBsWGJ/sj4/bQRnBbizXlZDpeTXmvE3PruzPLkJsQ+tR376pMRI6vOGrv2WAw16OD1URt3r3H32Oi7z+9RgD080nWNSqokX8r6KT3EVVu4ZBnyaMMLqaubIlTw4k+Fwfd38gLcWb5bQyUPH1jFm3LUyQlThX5ddv0OM1Ni3pqE+lJuU+K7tCiW1Ooa13Jdo7eN55Ufw103EwO1UvYFJGCJh49kCjuHgLvqNlvn/dKVBnufBR9jJ8YY0/N+73BAhI2u8rBaI9LiQCjzEcMmvlolsREHGubY9n+6TogjTeE5+G0QqzvP4cjmuVYa7umuGO2DT3DKt3eoFIYw04/u5dLivyA2oD9ikiLrCBalU4P0avlrFSc1VirKdjZSnbdvhFDwAcCwhBMhcbm/k2XdQRQ0CYeWbXqclPtXdYB89lTkz+FBYXE1PksK7lxBMypxm46Gub8araJlFV/BLMrBvbMy93FfF4OHgK+zy4drPd9QKxOs/69exUNR9ZuoONjZLI0TMX8F7HlYrvFUz7Y+S5GB43QK48UpprD/bW0V1+8cHGvVvZ1zKAN9v1VgxMGh61yJzF83GDC0QNW0SsUJTUzjC8LR9LMitApLymzUrbERwy+4uOlN4VQU7rpfsFDjk0+VvAgxRj667vlt/1X1OZX6wk1Uwpte4RTV5LuHBDUcHUDM+MGF39RPMsyAkPTeqftne1SAVqGImFuoiNJeQ72HIXwkljxTAEuM1Hmb/NGlLBWIZwpH0Cs8PdCn4Lfro6oJFbb0ab1idJlMA08sZd2ogfTNgWRH+vUBVWTw84MI/dRskjJYzrlrdo24UtntnS7bHh5pUytLJasBVPfSic87dIJKuyIdWEjhgjawyfTIX5yuNpcKgxnD7aB0ygmoBxa06I6iYx7GlEjE4+91F4OfTwhfINjNjEP0HaiM+djSCg43lnzxJugniuzxFy4qoBM/n6qgBsKT4YSNa6j9Ai+3EZX9AygnQAs5cn7S6EUX6xMXE/5BBGZKgtxP0sRdnqzjORHpavRnkPJgR0e1ngRvXcOAw1qVbs5cXEmJO48PGxZ0/92J5r3INJrWznBdTfk2e4f/kK82REg3l/xLl7NBLrnbn1FolwtbDQq9g76tX/fWm+etn69eO7ThFomGkOC6oGK7rk1tWbYYDVgYMpfrbCbbkRta1ljst17/mq3gXKEiUQb4q0BxWU2wW39v7sd/+ERbfxBg3/G/g7oZI6b8TEsA2qWdUocTeEnZrqjxOVVSuh1BA2gbClTsJ5FsXxVJl/pt1qnSV7PQUYsihRLh8AA/4/A7CqqGt/qKsEWHgqBlcYWxSZ5whSM/6x+qn3Pq9iMTiqK0D8CTU5GT/6S/vKL80CW5PwgHbytCwRr7C/9BpFIb5wwzmKwH5tf+wrsxfDFSraMDjDMaxs9/h9JRYSntgAQsVnV/CFywuCtxXc8tr5u4oFZdInDyEggtQnCaLuzqOhhXw8Mv489pQfoWqDUu8mrbS2cuq8FmDxP0KZCXuXiozA7fCMSsZrMHOq4thXCfZQrbL8nOnce7XuIZNmK/62nhN4bRtCzIDHK1fMNlXFaGUCTEuWfJQJ4o9TEa8YvKULHxxoAlb2Jp9/ouEPjiSubINRSB6G8/5NtW3fXWQk7wZ9NQbKem/kAwgM7WxlFljti1QrSd6k967vExhRU/MD9knfepawM2lsx+sHdlshSYBXWqpProMfCRoTWMPjD/NHAuHAw4sWtBR6P3tqAjMUA+Uskpwm+HXKRmJAYgQGeKdln1VRQVkrA0Xz3nXbHcA87LfIb1VvnmbP3VMZaXVZgGwtrQaOcOdHi3tK5E6JDN1Fg/2u61/CcscnkRdfbRj2gM5SqKqUJuPiWLCXNjGm65/6I6flaL8/NCfAH5rpOwguajd4SgOD9jJ6pECgS/VxJ4joJONlDi+ija4C1sPXLunr3pAEOazZrhkiIMmDU8ANGe+dEsF6tuMiRIqJZvcIh+GR6aaSJHGGmSSPcZOiqZ5VRB/Yp1gFRwBgt+f+fb35ya2QoKmXwb1nJwOD12n44++geXda13Y9j6+HW7yhfDZyde9jJ6U1WzN9wp8Bp3cS7lDFLIjEvECgwiFw2rDgqQ0aatZNnLsp5s4qp6sP/F1H9AsABHp/+NRaMxtS854PNW9aO3IyYniprom7ImJb9mEXKiP4vw5g24X82UnTym6aLurRfdKRorcdO3nRn6RvTBatTue0VutSrw82Y3xf6kbtgWBbF07Yj03S59eDNcVI2MFa4ZQD/hnE6cbimQSphHjj4s8WrWCVdzBGnoPLOy184ay7u6hQlu+5QMgmZYAvwzxwM/vw60wv4qfFDapnK/9wsRfTZ/50JU/8E3ba7o1JVNbt657qouiBq0XmRd8OoHCRBgAOYMIV9e5UBi1bGHK/+8YjdItINQ9C17uja3BauFJPzhmsNZGQDiiZwHlhNMpsU0jDdx/YB1bctxzEaewcg/aBJ5KNGGpBihvHqKwze/IksIpww4ahooLRpBhao/D9ruVNCNuwwSA6MtRW8tXHRghmVsDQr7bvaCxLnyiFmQ5wXzHBeDmPHQ8TXW9x1Y2LH8K9YpVAiasAhIFieyfCGBzcHTJrRY2nN+/rbWa/fhly2rAOiVdml//7uv+yXP4721DGwzPPlXUoWVb5Ufqtr8ql1gLrL4TnO/CZPbQbdhL/CyQNZQtKdH8t2PKa59HRy4fUpAcPU7+HsmNhgS9HP0TrIDM0dt8MwWgkYyTm1TCdxt4FS9nlsjZsf4IT/ZO1yatl4gauz/SYSLrWEmo1fc7snyZHJ3cxGe2nIMRbgbvbDutDBvfi0n+nwm7N/Y0Jc4SPR/jowz+5Jw0J1b7Qv6Qa6wIfiNqPjjb6sjqtzU08wrjEZxwG751KRtywHbUIoh9Gge520lA0orSl4AeB9iaZB44A42lmdzL3G313Jf8qR2bOoc6Az99vKFhXMGYEfeqAYvHixxc5MHeeTKEXMKQq9LoaqkpmPXXI//6nq2mHyAl4QKaxhN39OSAAP7/ZtHOVXmV0FMo5fNQfKsvTur63/HELf8MjsDuTaH8tHfFBRL05a2OQJ2XQpXdvOHUcvMgBDIJHuzwjz5DJirQ4woydyr16yfJN7eGpDeJJDEf/M2fwYbHRA346Zs+Es31Zpbg+SCt3W+ou6eDiZvpMhbvIjcsuAiNiPkahIHb2yiGqRBME/+wCoBVAdNI7Dl+8z/D2KDnXnRjeqE5WfVQTOhYsymA/cr1TiwBi9FWzMBtuEdMnLot/41vj+MVkDkbGZgj9k3V/frLNJgU5A/JhhV0vXGhSkfbd6Kai+gsTw4zBrsq0MAv7iyYJJyAg6AyHeZTxyk0q38kzLuGwK609GWEJ77nVKnvzQ7EOx6nrz2EuKji9vz73A4P8FWOMVZnCw1f87paah35mlcjH17D+IAKcpD0NTx9hWQ9ZgOjGWU0qADTdvyE5b5/p4bS27eESNkvJJfCvBDNFXcJDNoRPwNc8MyUwCffN7IPSh+lvrS+Vwa12R6IB8v55gd6NQspoirdmYuEjBKHk4mDS7egGkum4u6elWtC1HfFufb3tQkRK8oMQPgpzoT7Qk/9DSHyE/4AxWAyzyIUBRSHX1qd9MLq68jUNVnoS65bMtBXYv2W27YioJUGpy1WBb7VjuCt2Z232w1mGf8VIO8piMr7ZaTod7M63nNialLW6A0RWm2H4BxUaekPWWGURXh4aHJvG5EpPIUO8PtqiTRZfzcvU9K61Xl+/eMspBmf+o7SQO8qS22Bghd091T2wOOnET9YUKXhnncIojqSlQ4nWH5lHewCaaMDyPy2YR15oTg6ifocDFI2WPG9X66Kzf6EcpRLu/JuEqjTQHQ/4aP2sssnPlK9jYgFfk4B9Go4xJK42W4qcxeMR/2i5oVPA0k0+yBkgFg7FdUQzfxZzBRCisvo6u0vLmDQBWOiATAXAfXQfQSe6ydMvMh6po1E/iKFn5dEMm73L28u95Hgy6K6D23Egcocza0rutoIMdeurpHfAMS+pCNdqQsjoZ+XwJwnkZQchK8QXly1KKRieUo8/LBPACzBHygswXFyNRZrf7i9Y0NneXxdGdiM/cRV5rTmid66lIzWAeARXLD/ZuGlQeIGC/oWvJcXo08IBjrSE8oh2Mn4K2LQWnFwy229BBbi9fIFs6XUD7tz9DYGRiZ9NdRFtndRHQb0JkPiI1vJDCRZSTZedFJqAL8waOM9ZkxYlHOPLZu8tjz1bx2wHqeCr1MurBeSxlQYZgNH/oJ6FTXuVv05pwd6EPinswfnqrHVDu98faBIpzGC1ZqYjjeVb6nFtDyZQs9tKBAUN6T5DkzJnN/ioWF/tv36nn42LMNBkx0BpCGz66YU50jmsZNtxqVigc04Mh1krOVFa942KIMJefsoH4myZgDZYHREeeeEUJ+9DVxItEueHzeErMZjPK1MWlUztUvJLj0A//kHSkNh81yo2Jsix0nDNfqORlskwKfXvUIH5MTO9+fqJq2QYvORudegWIcMQNjGtQ9haEDkPd1Dp8OVuEhJEzzAL8dSWfQ/M2ZHjYhyt8GugNnbiTDueiYdlCHRkPEvLr2DNjiKFAgINemiyBh4W60IeIZnOIpIlrDpXne+gcNgem4z2c7tKi1uq0IBdwUdXxJ0optmztjTilJvmS5IdytmGZ3qA20WcxSYF9W0/TcpuiacyL/J8rkI8k8brnEWoi8zqt53XIDDduTeCN0E7lVpcCt8hDbbRJq5Wh1V1G99EoI/mSSFUaA4vVaTxhWB/ZLghgp93R5QTEmPQU0c3iMIaX6vLECxtKgttjCaPysQ072sZy1RTUwuVu0oty7MtOOFxVMSltrsRyLP30YTLjRzDw8viKO59v6oYWlrIUdge9jSxnyZmdWwjHgxWkACmhhxlJiAKlPAq9ZqT9cjzPPF9VgJY7bGc3SOnmFh3MuPKSD4etDNQQ2VuWM2z9iA1zG3G1gslaYy50oRSh/Fgifge7SFj/v+cplgm54pvsRIdydje8hT+r9l8EsQR0yvRYzm1S8TBNrPAcO18l4EKdRBfy4lSszqza4TnzOQ6+j8V8nug9p5RLWs6RSoWTXmRVbRJCWj690v0N6l44WowSpXvxAUqAXN5gPwBtwIfMP/L05B0F31LrBUWQrMr++V4WIMJgkrDEMSQWd9lrD33/lPJ8HrP2lYASmJiz/f3TSP1ZAjMQ8DlP3pM/5MZT5c/faX2GXmp1V+jVkTZV5jWsLBDimyixxerFIANBZUkoAlIVnby1oIAJeTuphxNXWgCMJPJFAyuDvbm32XQdS80dVGomSzcC5Xj8y1xt1ZFj2e1xWOR+bI1vDMmJznlG2krRUM8khfuF66i6/wlHPCRI5mC3ouBn+m5Fd2AmP9pw6FG2kD/kb25vpE2Vh4rT9K+0513OV+FY22uzOKDtirK5MQFGsn+Bm4GQcUR01GUR0aNemDH7dV6owQQT63UFN6OJx2yLW1YjGz58lgPWZsRHI71ZVfs9cLBNus5s1f84xxHHLb/dOVnCfm0wJOSWJ/6vzYIVDtSwaUJHA7WQdUcMeNlLA/Zu6R1UaVBUCSKVLCX0dpC1q5NLDlm1S7Kv4r/NQdhFBjFJy6zmz0wA2dEW0JLeRoon4YH95STE7W4TE5FJlFUZ02FWQRlFgkvVEZthI5GvZqdtg1vevPzLFGCsa4JT2FSZF5BY/ij419HpvK6dW06dBfviId6nEyhfidYFIGROU8bqUInWjEKr/IVpmO58ehp6WOZJjQAXMLbd5sGPEslM3HSRCcJoRYJI/tyrm3rALBlKz/8BTuj3up+EU8VkSffqlhcMnXbcLUvFGvj6lkTWg+04evT64NfgBkTdM3O7xbIyfhaPkjIpRXDD9yLdzE+k/467JHxSQFyKBF3VqjHI6UIxU82lB1z3d0SbvnCgJp3r8wHcqWna665plBipSvsbBYNsXtw6hu4NdClR26y3IETHd9Z/XPPIp57GzCLCXWD5vwXUAxjsi4cJ5zyyyFGOdX2/TljJoTjE/AdIFjhgqjeZAGTfp+FRwCD89G14PoSnXwr5cr2HdM39o0kGF0XFCYqQaC0DdQwSQUVxsp37KJsl0hHgUQQ68tB8+y4GAWG01QwBWviOXJbBHVs3veKuisbCLcLLmwV9W1br+Qonat5aI1rcgJvKZ7AmCq8uxbkgSa2FRvgSKbIqMn3NBcgA9vAA/xsg2hoic3qi7XZRw4wSRN7ZNuZ9rBFmn9afGFrW9M7/cFpZ3mOMNbPG6kTwSx8kZmrcHqEPx+ouOkXVnuEf0Op5qujQrqwDU4gr4XQuYzHBYjDyIvDxrowYWZXDYYZxi8sbs9pr17UQtcLLWhdd2G908OPn24VzPtwc5kjvFff5ZLXPt4KPz0pZ5LzA5SoJiZcy8d4nr8OvmCmXowFabfOnbvawXYfCXR9ua7oonvBdu2D5+Znu7ss+1v6Q4/g7eS8uUFnjL601+NcHQMexrm3NbrczQm3IiLcXAbXB2r7n7DCCCeP49y93N6ldPRavfVVZtkQ0AbesUQCbASjXahGCSFLfW/XEO43cPX4b9jeCamkTQ7K8ME3Z6dF3bdw31N3jmz22Aw/GpJjgbE3Y6kbkqBGNzTFPFDS4IOHMQTq0EYashoyo/3jp7zRF9bKqJ04ZuH/HQVGjVrXdURZw6rCkkGjyq9eKlr+baIU1B/mwXBRq905L1bl5XXO0kFPUFmfNRFTDwOYpyNK/PbkvfyHn6mZlWbKjV9LbyEts8/xtzmaG6Tam8SW5zPCca0MnjnpMXuh5/IBA7m/Kauw6WS621fP25Wl356BP4yL7LysRCZiL/2sgJVrXitvUWXiAEMrea2mTVKJC5otPrY0R+sUXnOYHTbyo8Guk/xqJPaMkxR/A98w5GjiJhQyNI8dzeeuBSp3q8BVH9KFJezjgM+2yqY4s0wY70VcoJLimlz67260RzjjdgRo1FvCfkn8GTrup771+Bi31WVkudkw9CfX+w7BJ8OC5DGfZ4DU72KLM6zvAjV9lF4R/Qu/PUqSvwWMWum41ZaZmTzZrvaz0TSYeKf2grj1y8a7+BPpTSDFneKu9So7rPGiwfj4mqjSJs/tsVL96pa6/tfJmTjMrZOkOnFIEcSkr14iH3kjGJpmP3FhZeo9RmU0FyF6ZkLsMoDH+MpnMatkGhirJL2yxI41DEDFeAXOGc0c4g4io9yp8zX2Sgs+1vSSu6doOn/9mHfY07ndjldjmYWxHCKmbFMw7Kj727IXw1FSWtZWdNcq1TVQvPmBLMryyOpjxKpTjqxPs7sd+0l5dYo7DqdFoyAckQ9FsgCt5NlJyay7MjN0xjsLhdmmOAs/sy9Jeo8JGoJmipJWFh2zIdWzZx+f3flBL/cBFK4pVnoOfizipaYgipQ9Wk3mR/I7kz9bHeqFnqvLGHvQUO3JZRjP3TuvbOdT5YzWlBpUi7Gy1ZhHFe1EoacVXUNYNWAMSNniOfvZNTBBSmG7LzTPfK0tvPdLlgB1IFxJryy/gT0JbSIutCrct+QNZwEiktOCFg4r9MosnHFb4yFxznJ6DEjIm/jKYCuaFwNhGfEbsmAj0ld9Beb9ZI+V2ORLSKstcP/Hha4tkDTW7iYqm2PCDhrAUB1LP/lctoGZdOQF94dBP26nxE8S1tdOJvGypWte4uMbJlFPSz6eXUhnknSiiS1g7ohp1Tty0PKH+w3fYa+ZlV1ZCv3PP4wAxg5lJl+5LTML2xV5BpJPlDHl4ll3IlpTtvCeGr5yqTMqnxY3hq7fb+nriHr+GYpA++IEJASqn2ijkDOeiSF+kX5iCFn2Fy8nKBZWTRE0BlIVX2ATLwUXeN/5OyfaZ4pHfPMa1aVAWJiOuuOpjeUs/wPFtgPSl2XZTeJ6Tr2AeldLuhC47H14R8KmQR2Bhacl5xaYyztc/4t1KWpqD9EZ7KyvsjylHS85K+Bdy/iCqjjXyPIL8zZeBwClUVmUW15u5uxqjVflOKA/2awKXrZ45WRji8DHiwltPgb6BMaH/0BMr1yJf6XZzq9g5JDtUQSMFL4HB2R+SRl1+ZyWfHz2rtIwbVrFwY2sX43PnpuJTG0fQWkbHbIsYk/2Wzo90KLwzw+WfAtIAaNUuUdoWy6hqxlgQxdT/Cp9gKhxOLT1U3kwSN6JgxECiQ8ErrkFj8K4oYt/MvBxUmm5JJsz/kx0nVEvykEcrgNRGsIn7vheAdLkHdBneWYYTwhUreOVTk3SBTBX9kQvZ+UCjuEtjvatfZzkEqSEDQcghUEqMCCU8RDKogERKi3EewzxMdWiol3RoKJZxk9H9L1MF3JWTPKV3v9liiKJVItNkotmnnMy9E94jYsvYvRtt0XT7eHLEtS8ohAFjw+kWuz9bkhIsPtnrIZibeiiip0cYqSdaGrCUGqAkg0alMn/AxxnebznbTZw0wpp433LawtCVexukfHdrQxgbv7gFGYzykrM7bIvXtngWkTN/FEeI6GTuUxo1VXchsyI6kg2zolfcplJ6XRzygNALetLht+B63fhaHd7uSm1SBGBBcDOGJGGcSFbh0kNMT3W2mqXuovvWlUe+7XxCouOrM9WOpZxvKmqzZ7rdGKmJJHvSQpe71V9uM1OdVvKyEiir09xXEMLLFg1eZOBkP4brwfTEFW6BEBrznsMVVG+KA6oOGfC4z08l+8DDlvu/A17OQV3Lp06Cl+s5hRjG55bMEbbetI/RNn1LhGfGz9NVYtsMq8KO71rjKciOxDB/WSD5vVGxI3/5mf+7o3bHGyiG95gU0JkTgqj0gSicYc1P9KhtKI9u/qwnO4ktv7NcIBOGq985KiPf71yqx8Suip01r0CXx7mxa7Tdchr36HIPuNBjBeIDWVck8QxMvZAMqPPm8b04GcHaRsCakVuCrfAxsLshkwXxzBtesgQHEXaOANlt3dO0RzvUlZu/hQU90QekZOMnjzmQE3QLiWVPBIERsCWwx1iw/nkk5C3ZD7f5lm1h5HMzne8n/scN5Q+k8JS5HWW8Hi931xl5DXseDS6r9JnLDfceSHYIv/9AC8yn1rUbSTXBaN7+ix9JuWtx0jtOfjqEVo8Ja5Assz32KXVq3SSwuWZDADNm+ethoT1ezFk9aYZNYo/u+UJR5QPdoyOEw6o2a23IterdIBs79weBclUYLEm47bpwYO1S7vNMmUuGmewZWxZFZLR3GXh6tGFkkRONoxeKfCbPGQbXD6mxymHjR+kjoe2JzEzACgk+gdKNmymEiArj5hCJ6okmfp9k7jBd1qBO8KAHnU+ugKGogRVCAYSeSsI5fxI9RwUxMrkKy/rsHe47J1Lf9twP+gK4RYYDJhoT+etO1N3qzx9oTKrwg1ssiKBLh0BoITne12xv6/n3cqZGMSuChxb2eqgMIuOHD0GydGSO/ZGyN2r8FMCS2cu+dDnvoe8HuZROZqa9Ee59Ntkr/EzFAcPHn2Fr2EMnvdr9L5tY8fDMgvZT6922BziUh1lcKDakJEcQXMz/9/H1R3VsCfSncoDZWjthPNYnISn4T0onCuKurb95u2Xi885M8AsHf6l4hYlOr5oFn8fW+OvXKvkafDmN7wziyr+lLW9oSdxhO/x9W+myqSi4c/1YPhySSoNtVJ05gyOfa9gmvGHxmNjbfm+dw7KeleUa49shj46VCm17Eay+gD19AE5zSS+LVnBBAyZsasVVIBHJGsWbgTOfb+7+W7hUcBn2NSGLd31LvQ3lk/RjXkmUdbBip6Wfk/Eu0aOjfOCBkmB2yLL3Ej39A7mMGjw6RU+MmKD4cfLPGnumbDCBb4zerJ0yYsz+MLX0Pn501Lcnr+j1hsxusAH3OFdh03PXFXfFp3uq+BO2Dtf7RqDbFsnlx7a57u5y4L0ovD/7tysG3jmJr468uPLrqqUrEAEK9gREBBDZdZh3A3mIpiPWaNgABr8ym3c3Esc6aBH8f2CFOAhZqpg2N/tojklfBCRQm/AqLYYjzrDxgQGEeGiQJNmjXn8EucRUPWyxsI54bF1zOjGYvld3m0uHNBE9jgdidmkFSqpd23UMFqeDf+NCD67JB+ZmFzrpVmG9vZ3Jn91cxV5UgC+zlDn41C3xp/DuIplAUSd6p0x7eXODam4ncsYt2YTTwZPMtvuuXWSJbMz9x6rSUA/Y1s6PAATtORnS6KrmeElkxo9/HfBRZbZsDxt4MHJJeOOc3ftkmYhkEYZxw4DQAL+Vjah39or46MLshGCacowrv0IdM/gbxodFIRU+xQUVZncOAxGZeO4kb89cyxrFp9swIR/m4R7YrzIKzdFYwAmOv06LCnBJe75zvld6U/qzADpxqLMaePQ6Wnl2MdelNvZGNrDNbiLJJC9QYxhVg5vUVMVgb2oYdIOP5+NgeP9AodZjZPrl6tfpYRIaHgDzCKCRBF6/H9czqpvP7JRjEkG/2igkpWFZ/oLsjZcdKVYzrnnOu4g+rcaXf8nivSh7rVGFkcZXURpzgNyYMInnSF9vnlRrhMU06nrE5bv+chjtMYYED3xYOKnbbKTWl8qobv87NF5RYCE7uV+FJXgNxWAUedXl5tyzVDPkRC+QjE1ze/qYuQC/C6b77IulTqvA0txU0GZtYJUPWg7D/fbnSkAKpSKOX4ana3/EftV6VJtnDZIh/DFZy8VWilQSm5Tf6eVCPt4GlAxRXPRy9fAnR181u2s7dGtN2nQrEkTZaRA3oEC/5h0XNzGLjYoa+0OVYUM2yhudgesgTrVHwEtFAhFJHrdIqwP4r/q0Ko3Xc5StcjPiwFViMTdF0c3JcXiBXtIBR0NllskK2D6Kqf+fX/uhTOVW01cd+sg1onh7fBGIO4SUEj7uGNyQTSOwGay07cL0St/oPu8fQE0125qd8f1PxY3l0/BMC5H7eDgHdCvW4HbIvvhoSooN6AO4Q0bYBRfUWU5NucB0e9DTB7mBEO4UdTy7Tqs3JJM4QMiEQm4BKkKyvRo4Jm5+g9Inlq4Q6ub3ccTG2UkwnXIxL3AMTkwSSRogWJE3sQyp61ICtDAx4jnXDVHLcNDduStg8DT8zcjjgBE84AsTRrNp1fDVP7wmiM9WSB9x49mcK4rWLvRVGTGqxwJk96YaCW1RQWF64HWroEu7w4artSLhcQRVyXZwakmpHrGXYradY7mJpElnxARqtuEYNPteXhtno2h+6xLXr/9elc95jdq8WWNQa+Q7KGDbIUZdz6dRQaH7U0CkEU4qOrUplEtMEtf6yjeHfzNO8AqyFQ1u+sDbkexAiprksRZUiQnCMPItMA38IaSnT+POsNdGrxQE5GEIvQDT/wPqDIjWCxwCR8SAgJVONZuDzYGC8gZKRlSO9rLDJ+Mpvrl2a7TpOtUtcBCeWDoifRPB9vP7nrfufxslJuy0mCwLlExZ6BDt6Oy4Ljyj/GkMq4CwQxsquDDfNp6nKAA8svzSS5SbHj+GVuqYMQdvZZCsI3FzjUiyByyN8tPl2CLmzRyI7wf/ZIZpzHZxqY4avGAeniymu+6cN3oL7zMrqy+903IBzqQEHi0R2ErfNrE9qsGiGi0CtoaROdzS3nqjXjkARepvK5FVOI3WYM58TzA96zMkGZbVvj6aMuzTwkUHMrTuaJcufvFZdUSUvZ2xM9pEJoHzT18sma+mKVX3GSWw3daxBzjQzdh6x5c24I/i5d/fb6pdPLcviAvmnBd3Pe7SZv5X6tETRWD03v05XTtFqyB7HpDgF80rALo1K4SmPffcwvlovpXW3LXXzc1zwc/V8WVYQXtWRUT7MGjpqBwJ1HcuaF6Ng3zBwRriizsPuVWpvUfOKC/c2ZYRUMJlujUkDDPwzjhYgodWpYU6dKCUnJ4N/nkvMH49IrMRfFqzcU0nlj6Jn577+ldykGFEmQuilfnWNbgagzjOUGdNbaSdgbmkQ/r5YMYf2d2UV5Mz18s3EbrtrdZ++s4sxMqQcO9nzhyA0aohjgj6kEcsb4vr7ho1bAFFR5KuPDK6R/tPQpe2OyhTgGCi7M4/Gq1Q/FKdppBvl1t3TLtN+VtNcaZzEp2Wz2163atrhoStKu/rBTIeMT+ntgyl8cxTIOb6JVMUhnfdBoF9gR3F0piuP6l9SlW8ygdgK/4OsHwsuXAAuyBpbE09DLYN3bewGDGIGy5s9vN3mO18U3YMKLnS1rtyih+dATSMyVP2AIB5+/mMeZWicdyg3i48S7S8Aa+0s9+ICv8vA3I6OxtwmmCSkpuQ86lsixIGgNDFEXWLH9QyZkMOKDlbqgq9hhCRaiwLENrglYzqyYDODY+TQ3eTTqj6IMNolzIR5zw1DmNVrkb9wfPZIKHmYQsXMoxqyAvAvn8aBRUft61sJFB8Fdq1mwoapb1tc5ZAia1F7Kl2o03O/VOmfnZV0GmKv2Ys1zOHQ4AaK6bMdUGB4jfk9u2+J+K7mC2M4RfRevYT5Uh+b+5lHYPfvmccBdLI+gowYv0l8qX9w/bSFfN+kWqTBoChtss6zbCj840haaVecrQx4josOjnFGW3WecJS9OsDDcjV8TK/4bfp58jrQgQz29otuwszypKbMD/VhbApUlOwUgzkx4w0zt5mxeb2m3SZs2ahJAFcvKx5iTdpaWhq0KYUHsP25ZV7xO3r5atQMjUsZjMWxyDj4dFlqRL2edv0m566PVDUbnZN5oIPR4FvL3ePoB7v3ykD+T3J5T2xH6iYafi8J0ngzj8ZkAC0/Y98hHrsXp0KLAlux3Iur5Lbtdg7XSv9pnHPp6FRYwxG80hhL8hjcoSTzisrx7eg9+hMllFaxDKQHrlGCV01+j4I7t3OoJTMNhBTBelOJvgGf3Q1Dr5TLXJlq8zESMeWtjIuA99pc+PAM18uyxvCR5Hg0jWysVOUkxr6QZi5YcO14/K8nul+8vcW2KZjtwd/CY+8q9W+OhE8WoN2H6TcPO6nz74pkesg8/otOFveSH6F3Osvf/KkgGLSBmF1styXLQkHznV8l+xO+RwY+/3moyNhqM8p6ejqVp/CC+DfTbRTigmFbRvQnx+/tvTAunHUH1iDQcVah6r7i1ovZnPvu2UP4A4N50y9Y3M45SXNw6Dcel7u4ozFGk0FRP2N1RUlCxqMPNozfJ6fEYW54808i0tWBEZtZX6mfkzqlGJUh7v7IfwlukT5mruaFq7Klp6OMT4dY4bsamhoamVywnf51CK+TO6TDq/OYBmhA5iQNAneD0GqvTiEJt4trfIEAYX3K2soW2BsVXu/zmXRoXyctjDr3CarFJovAgoZdHKmBTcsOhDWMtDKahJPQsw3zTFT2VT4T/LjotwzVmRdEoMMsNNW6+IIX8wtbLsbFqbRDvZuAHtvIMQG0OLu8lJc9+mw3vozL2dfBUzWIwhYZpIIBSCMHd/o0zOfrwwX2QPgiEN7l4TnyTLT+L9zvFp1RNjZlRt8CkrP6lrY5YGVl6D3OUdXQbXyLW8kwVZg6cDGWOlN6LGEHMQVkOfU63dcjknABk3Ckes0wxxmOLdg1GO3ZPuoPpNQ8TqyHYUdIcfAhbN3seoOlP80EbFd34hFej2kSgJVk84OAHIoNvSJogDKHrgT54iq7z5wfAROpVOo6BxoSnHVQfNd2vUO85u/d/8XmOGADn8fZWfwLgUwQhowEg+KFHePOfOGv/KRBQ/GCQI8SNAbXIjOfm9s7FqKU0+Qzm0toS2Kh85PxxG2r1wIshvzpaDA9PxvJkoKx5mI/jUUx4+TWES4J6qW5x41TCuU7x5m+9XqfIhBMYAciAiKFpFqK6uv1PPRguZCne9Zbmy65rZvEjuP1rKtfgar7t5mK8f2E9v2qtT7//xgP1mtjSDMQ8XisfvHJ31n+HthLFJIhPuVLDMM7vIw6rBjwf5zAq+VG9Wywv+ki87z7l0bi0xTEyNUtsVRRWFmyPqXGseH9qmVDE7Ea3hiE3D5yI1230nc/DYtzK/p5Xiw8tiWqpwXigdyYsG4nS9j/1DaYWYzm1Mpjjto/zXkX7i6dzHTGvksnIfXrLp54lhoV8sTiugnyNvVamvSJTwLgc1GcNEHMGtEBdx1+QQIQefWk8LLOvrGevH099tdiFQatgTqWrPhqzLykY+5DdqPWYXpK8/a9OC/rChnYr7j2j7KJoX15gWe+g2TDYEhjuBxuaIwoj2SiCwMrzVo5/BKaMEZtQn8jSvBL7hfwoooAv4A0AhFY0p8FO7EI7Lds44Xte4W0xhRjb5MXEFBjPVTJvtQCPCLecTZc+Qnhi7BuJtTqTeGGP3iDFsi0yaz2kDMGPgnhvOp5WFPbnMUaJM4oIFuW87EB5Ttr/csV4tTiyuocPnQctGSYXePLbaa1mt5yXvV8W21tlziXkebhCA1Zqtx6A6pH5OjAhpX2f4AuZCiMuhRGRQbpee7F2tGdhHm0KAaYE3VYCnNmpFJ5d1KOHyoT/kK4v+FGv8ODuvEhhIrvg25n9PXJnnSmDEm9aSo8bCviNtHGpffCQcMB74yvRb7Myw6CR/CBEaRpY2+X1cMrvf1cpPO8+rBvJpq/5LjmmDw4H2CbavtUytNWLla/m325pYarQHPCDeOHn0aijffv0I9n2twalQJJdkH4yjyQiqhVil4twEMa39pe20yTCzDYnN+UIA0Ir2keW52RV2Nw/H+8nntX3rg3we2x/5weZ8CbpAm4aB/VtCYBbwnzHdYaxgMcYciP2pxztiM93RPSXPkC/njcdlAlatnMCoxz2IhSiDcrkHfZL6BOH3l+egD219gOfIf/0lzg5Au7/mK1SJLYku9WeH1pgI/7WD2M+ga67kzc9uwvVKxTFPctyK8KxpHs+Nj7E59R+CxUCbFv1wGlBDnKxohLJ6tt3CSPldN2Dcy9qTmTXY5OTn3PqeB7J0TCP1XJZiYnMFnx+zGHB8l6u1DcLi7lB4vMiFkVWESKAjdyfItFISjP4zi8Kvz218xmPNBcpCYPjvrLisxY9WMnI7euE9QEo5d4Kfxe8cNbaQZH91BtW5ZsNtgOAS+XZzXfK5v/Ml10cfqf6/cqj5IS8KaPa3wCZVpiNz9+sHUvjJQ39lj3mxlo8bb33nrukejhuIKUWO2xT8EoRS2+reUjtIISwi+sbzyVAtTAKVPJBE8Kmt7/elQpba+UYtQKWMjslyOuWDfvUlmxSO+UGbYP4ioMkk2aIeWAr4/ONi8mP5KhKU5C3+/6p2Cdt034AvqFwLdXJswRE5Qk+y8cGQ+jX1bE/V8NuDrfCq1A5FjrsQfCmLNOG43kb5eQEHG/IP2Rl2yjr3xRGSVibh7bSEJPLWIkGV85YP3QVjPS2FSY3QPJXZJsps0g/7IG6rXMGHToL2kyN/Z6rnglaNdLw9DU1nOh1wlE5Yjasv1EHC8owC4GJe8CcMDLbKvygWq6x+p2FtTd6AQV+qH6I4gguFjl+HGvwoLjNq6K7mjV6EjdqL++ObMlfS9XjSqmyEtElATIp7JmuNtX3bOBHOuJReSBkVyeSZg1zpt8DHNY6Cegsfn23mj1wU6JiQ4kllkd/G1okDvW63uIEItt14l8oc2eZSm+fBXs9vqdDYAGlsIVMo34owrCZwBthFnVHx+AaxAb9ULvxGxtGKqhC8jKIBEkEJVPBYNkWg2+Ww8AslJrVs8Xp3qbeZuNU3ekrudZ/0QPI5dVQJVNYDmdg5qR9woe92MahKbdWTh57hHT9M+PWvQk8g1U5FkKbI+R8CV18XD849vNXgqN2gOZc+8tj0jAqPt3VuLczZtnzTO5dDBPywR67py/xzezz/piXmmEeEKIu5422+QXK558mhFyQnelOiR5SH2f+lQdJL/v88ks02YspID1LqXSOXZW/XWLxZimTHcNZXeCFC4gMUCKKLReMdiTOR434ORSFy8G/XZ0DFzyxqgaDkU+dxpezJNNbJ/+G8VNzYNdn1iTUMqqxrxdBnVk1RxuufkJ/f4mW/vSlqjxBQfDYlEbO60ndyCBP9yFcz+uSbnR7q9wFCws/42VVtrMatHIct3NzNcWM1lbcUbeqeP2kWHDPDDfH+CFMQZ6a5vVDwK+ZjOnZ/brmAANkNuZF1xyasDPlRLOlM44gNLw9Ll1VKxJe7vwbL5tDSYgAW80R7bxEa9GX4/tqKreyekFE2LUqNKaVsTBG5GRdW6HZD3kBSEKuSMgKHRVjbCBMD/zHafIVPLjHMCmze4nSbYQl+/NaSJ42wyFz9XQGYomWsatk2txNaPKF2CZWxkSwblXz1bwzSnI7Ny73a/jpsNt2sULqtVE+0TV076FT5KxivnlgjiP7AlIB6HD3SR5Gd/tqVVn0Tl2N+WCxcHtiM9fdcBWQ8IZRTNyjwi283ueqK70V3hE8PilGUpE9Vq1XV62d7RU6npoTE/lTSTWa3MHp8O5iv1qR5D1G0wl0ryJPYm7buAykFRBgpGoQ6XcHdGeCS+tLk89FzeSMV9oKaQ/kWnVtjWbMvG1sSNY38gxfqAUyVN5o3V+YqWkpH2pENrl1OLZEfRjUrJMlnQ07xlMfnASwcilb1MSoZuK0fl28VMZQh2ArHQugLp4dQ9YyhfUTNpBkLrJ3t5HmPkf+m2itIe1mFsYvOGOeApDtQrG9wRJPGTeRkTJDCAyj2Xu03ayVfk6wC7Mb/qG875qoS4NAsKaks/x+AKaeh53/vIaQtjygQ5TJTrnexLTm8kYGjA9o+7p8WGK3ER8uM9zl8IWRuoYaSDOURWAdrLemxcMhIN43CIfMsRGk0zOIJaSUksiplJCUXdjypKPB0EVYfzuD1vBPsk0+ptmS7Yi01jz3XU/iLPlUHKWW71aSRLXlSL03+5ujIj9kreF88qt4b911JAUgIGkJHQBQnPPwgwpb3DxUCjeRaHPAHJiHwLaoDx2InWaTg8PrtCZWRk3wBU3lOwfEchirNVnHFzt3SPQnEB3z0DBDsEXiGiUmVHx5spste0aOYjRJ7OnIMiQiy8KFHtBEri19CcKoD00In65/kjbVNm0E4S96p/ejYI0ljEQEDFCoa7oqG50zP68qCQhu/Rtj4nejwZNBfNNeSMKYwF262tuFe3CEm87rziXBPCNnjq/E1QKoU9KJ1PgyKQOY4ggA2pCUYkdudjq8vGZzpWffjAgHr2YdKxEe3Ivp5wA87WmWJ3n1sKw2go0wNi2g6Mclow5PNfAQX/krkiAQearQuJki6hfaSuLiGW+CPHro8foWqcFOV8iEd3jbvuaOSF/nGdOqiV8YmzeyaETOal0NxuIrFVF4CtuRUVfoP+XlWnQOtJqoOzeJ+q8vz7Xzt0dCkz31oF0xmaMGP6hauJVRdUAcuOLcVssJRDafbLUslxTmajbPcFHxur7QCeRwOKYkptDj7fbYgpJeAYqj0kW1xfWv9MNCFXQIKEEdji8LTbBRCTAcER18Qk7OA/O+TkJnvz7kuzKWwSZVQT7NNzN3+1RZZUPBzEr9Byvqo3e3tunYqaEGYzMFriu/BOsz/y7tlwdscPLMOhMNwHJGtnljgxgwHKPu7kmUUcvNyumFVUpH8jY+DYCNE5qh71OTSu5we8JRTDd8UlCOa2VoAsd8iX2odBEX4ttjv8PGx0b4XAH2hcrZqY5aWQdnR/AXopiLOdQEKryB0/gMxwNBkbm64fFtt0dj9mE3c90IObjyxCtvf1FVWWtSATp5CWSNhRXySb+ZZeYflmWtIWWkMxF3wmUpb67MhNLn8/GjAx0Kk+LNywMbB7k07qxGcvvfZSkl6KyFPz+D7qF2r7ewUd+1yaJ765+J/eoMM3AHbtQItP5TmoSM9shuTe8pqW4QqMS3gXyVXKF16l73vG7xl6a/4vfvCFdMGLoDVHaxZAT1l/jtIIzZmelcecsHvY6msLhMbx9f83jg+VQC3jCw/LyfDKrEnrXt5ui8Jdon6PBvdmQ0qTcSyTso1p/fGzSaf2hevwkemUyf+FvLe7MO6jY6sJIl4sfYAAfNrcEMVWrCwW6te4PLCl7++MAah76/NJZelVbC6SGXCX8Kjg1c2n7kwTdVBRVTxV+7+Ba7mWCRpjFI5SX68CvsBedL4Cb92DoTIY6G4VX4I5I/DLmUFQM2gjQ2HNtYa2356JNgWyG9irShBRSw6KDdQD+XVSIJTvtrSbOBMEpE5ZKp0yuPSK8Toy6EwD5NCMZqFTlZcIV/DaLaIN9IeYy6cLWEugUUAlsinMMM+YrAd9LzRmRIEbKK02ZzPt9t0SOKx15Qu8pOWEDEd7GHxaGrcWe6LOS49OdIPEne14QR6/4ySpCDhoPqWIj5v/OSm97ielp31Qe4rhV7EOqkpGi3f29YNTVBtSjFM5NQlbRLZR/k8mQRGLznbPL0tVlKMsn00Bos4gTYYJpDujZExvrVpuksISSIguYg1Br9B5v22MPwhxeh5NfokKe7yVIx0LAiQPUVEWv9wcTupVhur5h5OnqLOnB+HLL3l0bARQAN4jzr3Mi80m+WZjAdxB6VXyCfQ2cQJQvvyDd+rYDo3//70YGWIi9RjtgF4j0d54WXm1Igv0dXbo99PL0jFUPOrMOqZPPLNo3ZXxyc/SKxin2cYFMpK+w4mRf8Ry5+EdZJL/kMv0Ak/kr2NjE7cMyDbWKAaEkfXkHtOIOHu9rtNjSdGygHIa12998AIk2cH29H3pBjwO0OfPjcfiThjDBYfDKJxS4aQVVZbiVWNfnP4WS1bKeVPhy9M/NV0gsB4YRjniKN4OFLKeXoJ5VNLAyk37e7I+NBOXoQD97m+O28705ADr5vMOsYRFxLO2t3QiGiLh3DEQXr8EFOBiQNpblXD83ZDXfMLJHsDNlKmiJHsHhWv5W9V0iYLJ5J+jXtgxFehhn9/fAPpVTKQ4SfS0py6IbfU7qUf67uM6EMYFFZ6Dcl/vs6/LLLIj58N/PR3HGvkwzHShKrI1xkN1t7/GEBEKc+Mc2yGSbPW94GdyPhPxBuq/5ezTaqoZgrLLCJ2rnNU+zf7CHsfXbOlwNlS6c/NIdlrWJ/ZC5g84v0kyor5QM84ul9ighx4xwjARF0qqn5wHER8D32A7kb/caS8X8m0LmBdzrrQ2nnHgzPEBMWW7+XLUnqIclPbTYiAUYZz13Ct5cMJGt7196k0bU9R82zsr0R3OtYPMF4GjqOb8M53LVNdbFTHmrVDnbtHaHlcxUD+jnI6gV2zMLKDK2djI2HnjunCbWD8WErbJJR204RVni+SlczGoTyheOw3OadkcPoYKkkSs8E9kVU9ESCCQbJ5b2zo1QGPsGzpqREHaW83t3lCr3+aqEixwareyKHu7uvBB0pbqS7blYDeXBXDm/Hxr6OHK+9kxz+XJrwn6dTV07iO7ZINW43Vp9YxPplan6rEPNgiAIGq4ZwQNgXjAJYKAgZT9YyHjrg02oDni+EVrmXI2mKaLWJJfIzI7egsg5WSRRzcMc7OuvBsYUi6Dj40HgXmbIemh318xLAhCP//d/g5lBE7hZpqtp9pmz7bxPjyZ5O9ReTUO5F6O2Q1gU2AI0cfrPW9GHZzcOViOMGFqa/m5MYqUrUSeNrio+f+HXKslMygMJ2/fboY9W8ZjVeOVlhh2IJmXQrAThIsi6cjlJErYY+L2+P9+w0k8UYNI24ZHYoiuiYGqiVyruSdOjOTJbsHnTDCgvr565Z/3YWkZMhB6OYJShkTLcGgCYaP9tDQ5Hc15HNF1GvisW8BRjwcyE4dHeryqrjOxj/q2Bi1WeLc0WtZMyQrZKZNyCna88Kt4eCstc5Wb0mNOItXSOFL0G1p0Nc9++DdQHEeek6TaP97oM6XFBKc3IbdueFYlJhaTWDJNLwwEc4bHhFmsMiKCUJ2mbsAIA52IqvZa5o84IGp+amWqBfUYgR/dFW77URP1iCfOyEHySOi6stIgud7nrHgUf8V0GZN8QFD1zMtsMTX3579mcbhmkkT3lsKKJTs3hDZ7OjTcNhYT7zgSZ3Dksr3i/ERp7TW8gPmrMMgDi8PuL1VN4yPZ4jRy6RFAmDrj+lCj7GBFaGfHBeR1k8k6sIJDaZLcippJiecsPATnE0+4Xw3AjrBkzE4vfZeoNGUzzR1KOZBB3E45gKhst8kKHVRlPAlhkVH50rvhPWkrx3/tAqHCUD3dmjjhvsGj6+iShn5xDs1SfVqDFpL3a4JOJQ2KwOMvFsrFyQ4OMIaDl7tYNDKqI/PFIoSa5kcrU8SvNn07GHhWngbK3Wh6dQL4t483kJaqFWgKgjdKdJnBA7RtpVV2C3AZ2EAaUv8jWZGPnq9evYY9BUcq1I3hzQ+KCKV4ZYzq4d0UQ62WOOmj4EkjnfXlD/bnpjHLfod8q/+PYH42Kpv4vWLeU2CoVb9gPey2IhwPiaeMrzYmJOcLf84RWUIAJppqAl0hC9zvBMiYUk9S0A2JufZZIVUV2Ci7YIFkYAcf6QEUDf8iFotXcrSaADOcAVDAL99vDuSt26tUJic1BB9PpYWfu4seCwEBNb4QU8RxYQ5E/k92zczzuOkK+0Z6zkySiL/LrFaFOVDQGkLj87r20bGROhZGBzGOQg/bLH8HiaZcdayAvskd9uPi5NMidOzJbwNUaJIyXuQ14p8Ux/AC47UcKdSeyv2TpOlqPSp2aRZf19/7CVFXlgi9ZVwgNxNTtkBH2sCixa448EtOjYor6Du7/c0RWekAKrPF4soSafRk5K+Zlyr3li+Pvtcid+O/2MGjkms2iSXVwKfvPETmJIcZ3eeVf+IsrQ5v6YgxRNqU9FSUwAsEcK4rKQ2Iz7C8Ym54pLs2VIDp7BY2HJf5pnVkWAg+yJ+avqy9agKATnlyT7dS2N5zgbhdsZd/rHLi2CQ1T3Pj6GIL/aYzuFPSSsfKzrPOCDxYAsS4yZ7TdGYlxF9liMKBSRglgeAFcaVsVFI4z5vJQEFtyL+Xb4/GtEya6ZHZUeRaG/0+Epvq7s1hdbmw/9H4dhUH8NZ/Ggo7Vowj18K5VSpwKay+6lKtBw3i2vNUNq8iMSqX+9OzTMmqw+bvKa7YnwtmSKbJfbl6wPKJjXVzeKPiSU+0zH4PT+KDslPGWPwp+SADwZSq6XxZicxJOvvRXu4o7b8gXBmL1/SWRiCWsbWfZZbBsZrD07mhswdmNyBykBD2Kn+Ssr/jbhd4Fn5fXABq3jqs8SIyQkQbZs1lhIL37ieKVITYapFQbpdZ/xyqtC9/BvkbWF6ERD2DDvuD1JI41fzOJv5WT8TbTQi2KIOKyERfeNNiaLr/3hQrtKQb7OTUIVZ6H0gQiS75/+WIkAz7f0Wt+Y5t+D7X1KWp4UnaGRTvl3HWrBf3vFLGf/BoqfN9y3OUYdF/XGMw3hO4tC54nvuy2KWWxZkcV35vAT3QmhOuKpzzbBnNC/3JT90PivNNUTkXcHoLYqbxc7kjhulPb/3NXMX4nwfdgWr1GRmv1O9MF4B5+5/sZf8wNmYrim5iMiBsNTy/BoImUlTw5XdBnn5L+qL+pa1UqZBfC1UYTCnER6O7Ylp4OpA9oMDFBzC2ZqTfiOgzAPhVh0hvP8+3BeRfF6vbE5myOutLnuNiTMotPWfkZXJWvAd+ascm1UBK3tzhFbspD/yx2lYTClXAEmTzKtYqKLOqGJt0idUAvwQX3rqNNEyxD5e0vzQ8Ry0+ldpdURGv3IP65RWjpXbh5YC0kd+bT2uCe3KRn0/wu1khA8gJ4CctqJzdKug4Hm7DCB2REbkPGVaUb7P9fGlYkZBNFgeZRk+Kep+SqH4tl8jEmlF+KtDfAXToGHWmcaFVvlJAmVGwatmeVzHM9Smd3iShga8xfnRe1KPpi0Pic1pq3pQvY51hsh0PMDgEAE+EltDTuCFET76wygEpgzK9JaLhrDmCtqbbXkZcgzVYIZE2avWduO9QkqSNA3IyOJnum7cv7Fr3M3MKHIeSI9sd/Vujb3Jn9QgsAm8olFgw7rADLxqXu14jmz3S9XbmwgjixhPdHM1lXhjxVqtRPO67fHQqvFoaQH/rhg5uunuLymdUYt/uISI2G3QANqVhjzXDB+6zpfST9xgxLT15YPWZgIr/foOfJWUBrKjLcmj7NunDzpxgMluP5QJncorTDeG1rhPd/MjeaONXIGRrOfIU+q4P7DaycvevlGmxOVnSuvgS9englDlVeQjrcITEoPNz5FxxtHv72TadxdguDSXAky2miWW5QKmnIHVbY59wo2cQ8cTDnND00jvsbpsQg0tzIZ0QCGFjyojdBWgm/tbp8BmyFBUAlkx0SAW8UgTJBsmKpPfiqcAkuZmhZe4oipBAuHIAX7V79woubgPCH/ru0swRFSR9ib4SbDxPRmezHCkLflVFvvnG97JWp62Dc+3k2p8NBCEyx/XNggh7oQ1Laq+jlRc5sHqmvS9eFG/K8V+runA/MeGsLoInFCJtuw33+58WfjVqa0UxeqZ1QYeKsJhY/jELEdVJsZ766IYnx0jIXJae4gKVc5sZexwVg+jlcfaSDDuPWdZKDFMu9ymDZFEVcnVIhFni9cE9u9/e6w/Y7KZqfk8dVUI30MWbE2AiYsSu94pTkxpPyaTdlS6Y3uPVIdBFtzL60czGrawr5k38txkrpWDohXrMW4CwMsc9NcVWGF1vx6hcRbTUXTe+NW+J3mergB+Sr4GzBGf6RFcEic5pPrBlVGltFc3Cr1EeDtdzGvNmhqnL0keeO8e88hXvi8ObqjxusVN7qalGA2hoqh5BT1ByYosJp5RYZEf/6HdrUJcZKe38HGexiD4eM1Qf6P67iN/SJ7gJ1HfU91TLfbscF7YRZeF0BU0zE4W0Cd9/iaeZjdh9rMkXGGjgh2Viajxd+IYM5rvtBF+R6zQlcLycZ42NdrlZmKtkF3hl7Z3UVPxFyKilyqWggfl/+PQB/KL7e7+Sv58E6RcQ+NKjNdACiVYZIdLoLKozvRbV8887J4BKmVT20UEbYA7keDV1v3Ee0eDhrOTwml0gkZaCd6QEatMpTBVDBLzviQo+560f9lhw4YrbAJSuEdJw1NvX5m7ejNhK+rk93QJCum/tLPPD+SxFyhyZeb0jY6KvsPdIAI0fPxbB1t3KNEi+ksF1vN9ToJWrLVl0npwVLvL51MS94J8H0XEAqbWmvswCf2ssgwIdg8Tw789OrkTVamTfgEWWIR4d3uBC+jZ5XurAyeot82OEp4lb1kABb5XKgzJh0VImlHy++bmQpRsEfnJyjBN6boRDZwbcY/dnNiU8JLKKUNv1A2WStJBBr0tPfBwIEEdFy5xKX8PAQHQxgb1YcYiebR7sg3slxjyBnPrtSn1tBbNlQ6z5W3yt5w/ieOXxT+J3i9lVDA5V/HWqGKI64cF8mpLD5LsF+ATaL5yyBCmAZ3H+DijMGPJJQJ9gEJj6GIGyalajXiAXCxMv97U1xubVXbByJmyXgYxxjEECs4kaR12nj3OFtJz5m4qnXvGJvvlH0NWsioYvrGO/hxwHqoJ0SVivRjaj+JBluXH3ObSbpG/NG5HeqOtc10TzRZX+k/cUbCS0BuGiYCLcbvTR01A89fs4gG56h25qoqpdx3eDnxs2k4P/Y8v16xdt0CGgbyjRUQanqZgmFFPh6wV5UDaDks/8OUTZgbhjfhk88H3Q2dVNhE899CFGYu2YG1O3uEzLsDEDxne/c8ezzjhQJ+Y7Iwo7b1URg4wtXG5p1y1GOX25XnKdR9oRq4Kq+CBzigh51VcbeMCNz16n5SY4EgVGD3QMOB2wSKNmXqJX4ftkydjoDTv3KBhSSk6y1+VM2NpcBW8zW6YUmFuU+Rw3P5JuHmDo8ufpLRCKSuAOWKcf/X0ghJrVwhD6mC4QN38+JQ7oCFHk3/6wWF7RvWTZGNU2f7NjI8EDypYruKnZj9tpvsmPJbT1Ja/psvg6XRRCwbQ8m3bP/pC8AQkgWQPQZpdIsYC8wAyZFhrxZlI7oKHQCbTVcgegPCgWWHBgRzpxihvrHJVPHw5ueG8hjl9JwbDdJVNWoTWZhsp5Zq3HyfpKCUVTfFoSRRvCeUXa6EDmplg60aqCB5epbRzlJGb2fH6wXN6dOIR1ecPQHlqRzdOqUHcfULrtgVI82FjG20a6Bbe4OewxnbeAlHj7r+2JYZVdZFlLngRXXmDUV3rshgjGUnkyB33T6Eb2glXoWKuFGnNCQZe9AaJUvd0F0kTupa5UhD0i6TYbu4GeDWd1MeTFC4CV25GV7oXU9vF97bBkN/k5LshteR0kgw41pRHa2VNEuk6kNJpER7yAFAPl6Pcd4iiJYh5cMUknsxmgLVCOWuZVlwOKnT3DAQPSfGOYkU64HUDTLdnHtEKBWJexuuG9g4Cddyma69kPSOSBsBGgTwmVM8IRA4+TwRD1OQOSIUXCAjXFFJufD4VJ3O1NnXIi42EmIvJa92VE1khpj85fo4iy40+iukTxset24RtbxMzWM5ZRDKRwHngVMi5AhpexcsDi7XdyXk7FIeeUB1fQEY8mD6tCM71yCkwvQAJ23cTKMm7JRzkwvx44Xs8ssSARc3Q/9vKAi7A4ZM8VRT+Z5rN+XSJMpdT6g+7k6vTQgnF6yKrCdUaDbAUkPBSLLEw4+sM8lGQASWkNai04HqvGnxAWJw+fWl8t991lllOpCvPQpr8CAcN0QWmimfhd/FFOw9B7tqlGZeJgIbSkEUvCrUP2Q/zE1ucf+CZNmQvM0JBTV/Aw61v8+mrpHD8bjcMtV6GDZ35kjZJ82r5lY0wjeLt+oUMPbB1/teeedZ8jY9C9L56/xPruzdpTGwZMdE+3YGLRnVOlvWVsX8RiPzgviMf3QOdGjSxeUICmZIWBkdB2+MdLqQK5quEVyYuQuxEManjd+Qt7WhsqOMLJumAnVW3uyj5eenE1uU7vM19SrSoBamTxSMN3jgoqq4QlcIoBVGQMcALVtxm5kjCWkjIKGeygaGWH2wVby0O9nMVIe4YrSgUOSDK7eeo3P8oqnmDS43YT9DkG94huYWLRIUtse+9MFrchpObZ9kZK8NyTiVtyGug+tM/ARHmHZsNyrbpSBrCkx+j7EOi+3EtJDR3ZSKYWFJcPbl8vbOGrz65WtFpnwIYcN1yalSO8y1fzuopOKnIsS70wQm2XuUe1dSdvnwIZ5kVi0OBlJQQithkbRm/cndV48ZiKj/u+Am63M/pL3Jj1S5h7LH1ARUkBg8XF98t4FoDIKSbzpcyfLhKWCVXcglR7vsJFaX85fS1jbo2wDO0nEOPGQj6tebfqBtAdonVedQ4sY1srbcfOsYNM/NHywK82F2g5dxFEtxYV+FkNNpquUvjMvIRa4XIzEfwnn+NgJgpbOXyGVFAlqV2AwKAvrvvl8RYcsmwGqK9FllAyn/PGsyIR89xZ6xVa9jmmN5/vS4nFylUpjPp6SI78DWu3g5/LYQXUw6aj2ONoMBHcgBUbYyb1URbKlU624s5top/IvV6/8Wu0FwVjkZnkJBrrLYchaFi+nFf7TFYyDmLTmWywMeY7op3GKTDY46/ZC6Ey1JwmY0tIBA7T3S5vFroXMMregaASWlN1AU8ES2oum0cBP6sNmwM5KhQhEwTCNOTQnkMQP7J+himxYk4I+BV5TemCYM37Qjm7RAqRBJ/F6C9wYhx76hz+C46xHGcqIXZ/nQrhrpQfLFIPFA6KUrx0NsH5jLjbxlOeLpmEwLI9QZ7NXzBKG5OA75mE/eOZx0t4FWA5sGJYZ+Hk1JVdl/ahGYrogQvkRdQ3S9sGSPlbE2pq8oN8EoiDYbCdMKu3gkaKIatfOFIif0P6v4XyoeyaHfuydT5nyaSh2XTcsJDXRpp8hoCwGqJdP/9D1d51iojswYclyeLUlPqmDWVBbJPiejPGiBGrKxfSKSl6dyxS9uQxnNPcOLADcdeQC3Fp0/uRi2k0AxGTjrmtXLPQmrSni95SWbLwv7bBQoP4gWUo5BKs/G/Wk6gaDkdVys6dDqhuO1FWhABAE2T9pCPK4P1Oh3T/mAtzrz1n8o+lJAPc+thQYvtKKVho8ZS0kq6huRMNGFGyxSCyaIAtw5IYZ98ByMeJpL5C53yxH4G378zLjFfd3pGehiePV7Au/7BQeo1VeqF/cOtzAKGLBROoikm8Ah0kW5yYv11gzh5N8oNjiFgDUpwCh3RkDMbhAkewCSIY4H1O0NRtHXIQb/qgLNNhoeSRLdxhvtNHw3bxzAxNyuRKHJwjr45yC2cXh3EmC3PdmSa7CwSPE5QGpD04O06tPayR+FUpCHQZ+p401+zB4FPlsoDXnjcbf/k4+CpsRtstGPbnfUjRDXli26wNFwXfQk/QP6FOVhzDZfeUd/7WTleMOsa/T/GVRpwxmARgHZ2tnBUfoyV8a37EVOMZMbCQ1tOKN00Q/ykbjgwlXk7UBZ7O5e37IFbLVEAMJBfierm0uOwVWqCfJZrMmI216qJcrEMFwnW3tOmT70842K5nE8Fr0wcYdvjztGVe5OpNm1tx0sa29zXVc1L9lbBFxgVgex9mPsU1UgGW43oO94nfMexnl6vv43i+D+SCY59aUQLac23RNIPOmJ9uSMEiSvL0rnlWEBYWhPpybDK87sGn9LnGDofW4LPoWdYsNL9R8szIf7xBjwFK3LfOF2RzkX29jwSnRVs4FbMBD2d/V2qIISpWLDS8r0NgKOk2MfG6EozFLRh01L/k6JjV/k+p/DRBeBDr1iAFXAW9zj5BHgggZJcTxvoh/nVUM4aUElGliYDyLd8WlR9pEMh1bwZuMYey/gxvkVTWeC4Jr+N06/YkrXvEbJHBs7+XObquZeO5PnR+yeIc5FQwBM1rwCic73aeuRBml9HWK/T/jHd3JHJBUVf1LgqGZrY2sxAZ8G/2woeQ8TsQb+WKibtKTKfYGfIpXg8erl3HpJtgUfAgG32dq7LQFgkTYc+rXQg5e3OLgipysN2ID346Ojfr9CiFIfcDYUyqKgBvezszkK9mktB2YAJgjKs/FrlpRge9C4JdX2Cfu/ZBmzOpOjUlehg57c7lpalAFnDJFMe3894wNElA9sGmum0z8AwLK39n9+WOe+0Zm9C46TAkro4vzJsQLtpNxuIPIsfv02glVl01RUTW8y/1Ka6gM+w1cKPNlIjphKXwjkpLAGBEKosZju5XVpqdh8atbLIP+Wi3EoV/5as/HkAhQ90TGdQgRuFdOCkr6FQn+JBWs4oeDeb61TQZ5zQIHNuqFK5sJyITI4JezQ5LGuo47fj5F8j6qDHFAsL5p8LTZQMyRo0XI3Snt3QyMnUd1FyOYhhHQFClyNSjnMD4/VHKYA2Zyb5bc+cjQRJDjUKkGwrWUjLVqO6IsegCltslgRTYnAWrb3PiSqnm+U4X7/3/mwVK3YLbX8YL/IUOBoNmhWfN7+Rrs3W5EAUVunLl2wtBQw7ne8JYXgvouKNxfPPAu/zo5y8iRWPbsOb76pKHsnK27Iyd4O1NfPGXp8bITiGbFY1zOgwLkruf1Ol5HBs401dG8Fn1r6tyIwqL1/XMu4a9LQr14glP2+STNOLcFePQ7sa6S8CS62chw6hio/KORY3kon5RaW4m8y8nbLdvW/uCOvptDyXIgh05v43mqasm+vkOmcTVzqADVQiLO52D/Snj4ervSZJ4GNHXzOlZ2xOffOLT8unsp+otySmAiEa3M8yDsiclUMKeKoVpjrlNw3Kc0X06qZHwel7yEVIoqbc6S9dZ+kf0pAgDzA2oGV/etDEXF3B4g7eMTGhFh3eiWizSRvKR78Y83Q7JuHsNDl4Ty22ruuzHPPojCF/2K/uaYNCiTKSHvT97fN7ilz/tyghCWKBflduM2ywv9sbELu+LxjpA/2syi684lPM4FCsUsD2rxvLzkkxHNi8swX4e+tNjuX3S9OYHPkHd0x6pE3ohonaV5Mw1YFU7Z2AF5Q7gNHJ/Mx3Gpyr50d73hEKcbE3NoNnWv5mi+MEGzkR5oCSVxyrIYVUIhznj2/YlecmApdxsgthQBLiK/6HRRjsoMtPZqRGfQcgN3IWpXbdhLaxKhQAZW4wA8J5WHjoxFhH0y/KzKiusH3PinbEUT8J1jiWCo10O9KkDw5vacn93BgI9FBMJIUhmSSTfY7xW7H03wG5C4lKOl92IwTF8rGLHB3BxqEnw9wJvDQ9v+hGvWVygItJWVbdUQYZ+epKvPTDRkn8Sa7Exw55LQMILM7crS1H4dvPQDja/C6kRDkV37GbgGU3c6vMhk5xw0kwfyiYhN4IpJy9fIIfHwHLi3SzuItbUwgxE77nAYQo+dGKxsLD8Q4Rps781tp1IZaawI6ju9z5f8VF6vBvRfVx5Dlbo5VQucnNoEiJ4tKJuJsK3liOTJTgxRVdwpLjG2OCM+U4kpY5H4185ZAr/WCrM3u+lYAm918xRopRk5JMGudVoGfR1C8sNuSXUKVTDHfXhJzFVaE2gmoxwuCYGiLKiX4g7MJl5Yu90V+4R6gdGd4HeVP+AWma8yYSJuhcACulK5uaIkof2t14HbaeDNGZNB+mc0xaaeJDxFUBfBpZwPJg0avoGsCqyl6LmFhOzQtvq6aIdOxR2jD5wkDfWWVm0j5Ex5vyhRBziw06cLxJkEHf89RUzhNCQfhKr6MO9OJbU8Goon3jcqrRqBWLvwJNHuCNBk6Iiu3N7bzejGvCIJmPAK3T51DRHDCvowmpj2YOnuLeH8F751vCz6is6WEBJ+KswSAdgWUYm5/hf29GqzchxQZs4dzuriK4y61KCKdZJAiuD7YFDlqthtAGbvu1Q6DW+VhRO+MGcl0YtBGIErjZz2UWVPwXjoagbUKSMM0WMIx3sEllxyE+IOBGY6zoQyLOsgk/20nL1nrBN8EJCvwjRhagRbD4XPRuqiV5KXYBm8UwKQuMXKPuRdLLO1Ic6KdzCnn8U15TyfNuxb4mU5OPl+gyLQ0elAulda7PFvEWJSfhKu2y/76rmKvDuotr2eDGJrSYDAihAg7NfEl3Lo3YiykHu2ouNyvdxCw/2/SMcPQO9kKma1+3jFrEfm3m/SCkxmzFd2bH+BlIuE4eRwaeKqeq6OeGK44bYf43WwUyEMHyd8s8eJRv0KUnRCBZUz51NmK7qlZodcj0eM2RrV9v4EqSwrlqbz/wm0rr7viAld8S1MLwr29esH/rfa1e46ZzUbjbNAbD+0qJZ5s0QQII56pF7pYvmw7ns10WNRn5qJkShxhX3G9olErrg+eeUvxxn+r97X1QWBUanCiSh8EtgRqCNMEZVrzpdizL7NR5lUDLEkn71kIBa4xozom4Zd9iLDV1YkMRh6wwZRvCZsgz+KHIrNAVu7RycoMHUXqrjomcq8ZdRWweg3m9xVOjU0Fp4VrN/k9lkcqapCg+bTTej1rINol6RpOoOR0TXASusmzj9IgOMF27W+rGx8V1mDYqEC9NFvXhrm/rcSWx/S5L9BE3ur0l2dx3VVphiGJcNoOuGOMgFP1h2c5xDBooqsTxCvJGQ8UQeoMCT4FUz/oe6rfEZKuzzLf/TNdFSM5NK4VEDIGZX/XteUqtEjWt9uBS+WsqOdDuD2xjqJQedoDFKPHxpm/pZcWQdyO5bJCkeoL3CMcdo/c2g82crb8MLGj/eUlil7pRaMqB2haWdkHWFFfz0b9vn3+IVfdCD7Id1ZLGPoy7L2mUM7rNfglhQ96cIGW8uSpZSPJTr7EtKkwaUZrj8Hdo5+np7KmG/8bPRTSHUGutPSq+KHA5zrPy+izDyQp9RYLE2/XhAUDFlZGay6mseBHRoVNvj8SOBCpaUIXS+9/sBDO2tSV3nlrc4jXAuHh9b+pVDLGYdOlPIvJPWIpkieh0BXVDbzaaHFS42+bXR/McrP9xgfNVfqR+2a8+SRMIWJ62LXga1y69Ot+5fyBmrWX3+QsHP8pa3vTJYzMzsAC5EgAsHcaru1sixpX3M+J+yhyJJX8uXCWlhvLXGAbW+WlO6D3i85Wc5kAH/C1yZrevQSU7i8ANndCaDtUE6VrRsViJbOKoac6fGx9XUYnLqoQb8XrblsTT4K4RNw+lnH36BVY+B5Gmi7d5WuYgaLy39N6mrcz6vbIcbaj+tO+iSN8/zEtAit9KyDoMZCO6rfecypsLoRmlWg5wX7/cYBtvv3W/Jj5MWtBBq7+d7BIaetepn7t4IUvUfonX9gCJfn3VcJ7G/tbveFVUJtuTAhMl8NWw2Vva/epbMy7ixlLBiap12eKp0I71GJuVMkKfIbokreMgHWN6ncwNb6emxpIvTCrQcKATqOr9/JUikAL5r/28ELgg9bWArihYNtqJkLPRPiO5PF/InBEO1HPSN9rY5TxZXAyGdWGXo3C1Zq0uyJJst4GPhVzPdX5t6jEH3n1Hr7SkRnzacphH/QC28l/lIr8RT3C1wGdYLbJig8SbkDInfOoTuKKWu4Cx/N2rZXSm7Sx0q+sshyQLlTm6o1oWe0vi+optZjAHhhe0i5Dj0JYB+7UVRnseY3seKnZV5zJ5GAxNRhaO9eolCF8Sm2mzIZseg/4mYse1hAll6PlasT/oFjlFv6PWYTKzE/AFuiZf38i5cAFPyC1da31onbdZ+DmdrWJIQjIqOlt7HbqNyu3irLAYPtFNkhE7uOdgn4a8gCx4SsmSg4EJObSt/YPVr72/FJTj+apFL6+0ShTP9CDPUzUXiqahFAKxd1onyfmn8/wus/YLg+kRoKGQss/tuOHMp8qdoJUx/U2fBZYsLVPUk651J1MtbC6fonF/9K8PJBAASJ40+eQqhfTUc9bx/oz/XRPdHFrw/zBDVolHnUoPN7r1SgXL3EZPcR8f7Y+ES4vyDNf9r0Bcyygph7f/KkUtzPmMA5raHIxW0XV+4CoZG5m5PcZb56dE8GCiyRktCStDw/9W9sB30l9ALa7T/e54FdFKGx+yGEV0+TJZn2gGfyp4XAnKgexCY41agia7hMg9tEAvHqTcdfak1x4CnTF7y+33tLq0iw/KOMge0uNA7ZMcxWfMFMJnWIcuWDRLhnWIn9I+g+PALB+lYhK2p21T7ytpYka6Mx9J//k4j9wZSZ2vel8o1QTRn9+a60XJAFndFZA1yivGwO5xHKE7JLqj2dq5KVgeTl8cSGf0gsfs/RC0nmiu5rUprgNCDcdng4xrJRGbLVY564CPhPfHh+JahDUHLxWjJYwO8Fk2Yj13jC4AsbFJHybd+duyCPdNHrLaTDO6zrDYl9hQk4OC4KJ+gAgGgd4JdeNOXjI9HDKqwK9RahX1C/pAPXlqt1DK0IKjgiNgrk61SqfUtUOQx2Y64demq5mMVyVQd2Du2qJ5rBKSJjmcbPOZ+30xGrEa8FYEbSLmM5VKJvnUxV2RK6Q5/3juNWt3sjXYfc0S2u1s1kiZu1GQt0S1lR8pwj8HHFyehNdGg4OBhamMCbxrO9lsJGY0g8UkyChdOTxEBnTfpTVX+3ofECTPWP4C9UvSdluglz9hNzSgr3EVh83O7+dDWJfvE6I967S1nxzrQCESsJG9LaBw8psomSH70iKgrQQB4lZ5i7iHsU/llVbr81hpJpz92JfZ7BMKCeKjYLitG0MKM5pOSixN4n1LF+Pt5t8FO45r9TvmG16rKosWbhWnipYcJATuOo9JQhtyO7hP7XvYAhFLXeI3LkZ1EWDgZpG6GMN0SloiKHXkWOp9HnITijif17P4LURpN3zH7qjQOPrbUvNq+n35Aod9hX3pDzPorRS19mv2Nb0riHRlvpkqmQHFwywoEeGSaW6iJ0RlEz4tHVg2jvr1P6GzLpzYVQQV4t9boKQ/IQBNKVj3xyVjHegqcgldYUXp7DyMLFApL32EEYkGiEf/fHdZoYQbNGrT0Sjc9wbj6aDb15U6QpWLAuXkG0/v0VFpNKTZLUN1OeQkRxP4Cdr2ZRZwaaJqB1yGGPF/RBURhTqE17Q4myRatUQMDC3AVdcu5lW0dTNDICyRn+FA85vjlQNCHiLm3AAMmC9mM90RTKMGVTVMzDKiRtTzuHMEoZR8dlEn4hrZhjOc9pFbyDjmOD+BHdP7WFKe7JvWeCSIEsQ+hPYFazRG2WC1QFqckc6zxKa/i0EfJnj5kmen4G+HLVNeJbYgm/a8m7sXsFm4TjqW8yRYngxM05ZvBpOJtMluCNEj7grRxQneBH3cIcGAZnlNHlQyG4b1in83RGVEC8TbgVUaRQTcJpxIakh60nGD9E5sgnDDOrjw1NR5DTDGUmz8RFxbE7pMnOd9+gjlOR+A+Xwaobw7pRwrhJv4hXM/ICJ5Ssv/4IKPDbvbSCIuIxQFXHg2D3dLI2FE7YJyaQ2IOtSeE0+dSBlnO9ab8ZxCdZ7yvykpxS5hF6MDLp3CzgrUAMsKvmpBhGMuDPLdChTDgM76F1rLoveGObxn7LQEieiFbT9U4+O40FQM4gqae3vCxF9QApYZEvHeNu+VBrXJJ0NlHbJ7jyEbwSufzPRdiSv8LtwxHOOWYwZN9aJbmEnGGnyjtQF1gZFvpQP3PUivNVWylN2CyzO7i3kZQdCSx6Lmg4dNurQS+90TFH9CsO7Y8EQYYtZ+yxLEAwKyl9+jcBG5r6K2OmfMvHuoM5u1L4PDBSniQ+1hXQOlq5wffoXhPEAL/gkDPmlPsxenxXb65pz3ZefJWJtwkjrr1tLGmf0CQa3s1l6DPcEEyRYI/ApwZPLKPrnfW00g4WDloMYUbefR3hfI63rswIeQHdVkpm6/IDmpV5n0Y7QHbBO/vYtCXisz4eX3T3PkotBd0+ykgyo4vBKiob+ca2NV0c1f0VynqCGzLkxrGepQE2mYO4fWFd6DmIKIVjTMoWVVtANHPC0NPS5E5GpEq8psk/NsicvWV9eRL3vd/QcmBhmo+68qGqNhFGsPoF1W5w9aH4E4XpJfJHf1W+8F+UkiwNtUogewuzkdA4/36DCVbrf9cTEvLlmtUPYdJlZ+6TcYjooehPVlHhsmInrJ3J8wSbSrMHuCftPSFbDpCvANhtm8FYDeEaqZJsnTTJ83qk0gtUTE9QVV956ZzqpuKi9e532Mh7JqZnE2QF9jfIy+UUAKyzid/qrgq+MPIsyKIm/yGlDSUuP0K/XAkgE81j5DUlnhNWyI+yogg6vZEruRe7NNPiJChhKEkpRqTzKZk8l0Vv5Vith90z+4GHhW96O9+pUVuSWrLd4kMXq+ZH+vkvHu0/+LEzgYyP2XnfDWN7ljDtxsmw/jbYA7NQmmRR/ui3VWF6ujRoQ/SKgfuIOjkcKJyKY7fgmqnnzlHhhfkw6+jfZTPrm55vtf1nn5xBPHVZ46NwG3Ay4a0C5wTD4Fyn4VuMChcDGd2YZoquUyAjPZXa0N9woVfuFQAuvnoAg3s7OfEBN4sZ7RESNsyEkJbcm3S32esqtlgZ50f/3Jnfrw49JDl5zE//Ufv4AcVf+SW1hNerTNVQ7f0WH1zzatJTDYj2IzKtj6dHlF9kHKdDhigFDEhgh2CvRgVa99Y0vImsY2ZIdQSB8PD2x+pTtAcx2Vjlb+Q6b6XZ25K24cJFeuRnsFFEOkWWO+ooRU8JfAgepSIPoy65ga3GTILmwu7aHwKMCsqhnn/efafdGbN3R2oVjeHVfVUxmgsUxYYz/lfOlQ3aiUyQ5aBlpbMKAwTUz/+xn7khAKOIs/FTzDliZL8bWBwLhtoGqzjT6d9D7USUMYHO77eBgc7AgvZtntZpJObz7aH7zvojVPog9ePSOa+DhSUnmG+4UpXf8lOtGRk3ppZR+KCC9sOcfh1/4M8wVkPPlfrDpF3hUAeka2FvO+7MCdrxSFKXFhnIgC6bzfBsl4T0b/af0dUCR1Ij9ntR28LB1GYScjzHceJm6rDDTea1KCaIVXwWAg1leRgAJPdCilKfa1SrYuet0qm6I6RHXP3R/yzXZxoVOFO7RpkcnvdWsM8HwBx6N42wAMkULZLTWpAkJAhSwTcGczX8cniZKofZu96vimuUfSjjVjyTx3tyTALnpAHIJrFrYd46W9xFt/g9NRh31qT254uHqEOPDfaCrv66gi2z8NI9KidBkR76+WwuyiQhdsWd7qI4aqMI1Mg44jbX9v2ugRcE7GIeP3JG+4KMaLdzFC8N7dzRl8zDjZ6GEfv9xoYjkeDYJrigxS0+R7z6VX17KIIr6no2OcKHCSDFKJUNup2vvvFT0MsbBIpW/Cg7bzS/Rnc99ZvvSFSTq6YECMKGYBqEeLUM7UBGom0Bywf8X3L07T07UscdNEmfbRT/XaJDQ9n5fyW1KYNNsr7QCZDjqQqu1xoLqQrO65EUN3GpueNw5I3PmesRKbJCB37CDPRDPPM+eDmWPkuu0GIHaWproO2pWirPI64PnMnzIVuj9lYQX6nfirOlM2U7cE6NWb8zO1EABdCdTcPDb3URpP5F+1h2CspFibcZD00i9qbV9rl/nW+j+7xepziRxMtQund2tVfrunv9drgHAa6LpAjRVt2ysA1Ns8XWiN65pWn40DvTWWRz0WCD/bTjKC4tDss3lIZ7SqR46wpxg2X+loTh6pYHZyCioVlI4mp2JVkUCQ77p/H1Q7r1DjSUzzUfTVIZWRk4Bg/mn89fBppvG/yKRzYvyWi896Vm91BplkzQ1160vg3oXmTGGqbCeINYVpp9D1ehzLfJEmjral7JyhZ1Pg6ka4cxNftcR8fFE+O87wBL9wTxpcwQaWy05zB2PPpJW6K3tiCL4p2WG9OcgfuGNlNY8g6rOFNyZVvbSLub22Q+EDPxNJDMDKutEZFeHRfydxHRQCCDA90NUoUNNkXQCkHCCCFiRgUQKJ3hREEIqMrtkYqGM9hw09y5vlwTcR4F9GvYpEmGergORgc3vnFcJTFO53NjZ/Z8LFQJmQSB0yVXWcWFxpCTivn1DMj3+xnkqf1KFPNdPE4+hvg4NZZ9ru/bgo4ySsADlt+iw3GhIIr0T47iVbfbxrJhRjZmdG34PZRn84we+Z9YpbgnnnBgeSVlllJyVe3BfE57LGgzRDYsHMnK6hyqfkady8lXKKODv5aedyKmMbC18M3r8Knr5uJa22jpSCyFDoEtuJ8XOOWD5Op6qnSJNynL8zcCr8cDxxMn0rOk6hjZW7piRncZBGNpRGjsGpgktOc+A4x3ty397ZA44C3MRjceAxD2kbEjr2AxY73Vr+fs2+DEBgOMfKTlIT4vA4bY3YjNI3bNgJM0/BoqRWc64n6WFWDPGZVq6w5bfcqsqSH9VJGMZ5iybKwDeNfMgnQyDOzv4KSBD0XC/Y/QU4KQW4azrjKzFUIQf+jgmJwr/Vq+qLj2spuezXJ/RGsvfH15XYD3hA1zayiP7+nhCKdadchlrzZNK0ath0Mp6izSZ5ggLfJxQ4LFlpN0bDhGiRo0i4iQLfuQEKaHm+1Y5CUHW808wuHpFSA2gr0vBGGFqn/GVGzO6AovHWChQrVdh7JvkOvDXyuoR4hr5Q8Z9bG4rotWs5dOeWZ9I1jeyStV1uqbiNkeYTI6CISLSZ2eN+Ohx/ZpR+eUWaKECG8kQqJEOOapcGrN4zRCYxhT8WCfeoW6lx5bRlkxB7AaT4efO+NGQ8Dey8MF+BJob6u3/uokLGB7aLpD2tatIucoYnwualTVNpaEODdc8Of1dPCRCCZbo1KH3NQWKHwsaVoMttojUIm6yQsfBbS5Phx02wWiCEOczxJfHq5nsy0wbHt+mM1V0GUYon7+29w+LSMzMlyqWJ7XS8IPCLlM4MMiqsbOuQ3S1vubW+8KaOTXsrDkRIF728SDNkI2wO/LDKqxI4frBW2BaejpAj+lD/fzucjsJ8BhT92NY21pVsGxzHabIe/5gBZviC57RoM7Th6AGwKTvTwLcUPglAq7Bo+EqroJGGA9wqE6nyuKc7NZpuTcT+Yx4dmK0GGtaAMbN2XGEO3o/0sN7WdLRFcjkssWDopXAGY3kdUMagwxuqfl++DqNfNB0EyxM+gaSn/JUz8UY19T5k6gAzD+yN6IUXPHb5DK0YzYh9jRpZ63gWjD2eIH0jhZOzYriIu4rOjf8/SUW8++9z6ydnviOGbG5Ws2UhZcZE8VPdOEAZHKbzic0DAMHYVosmi8F+3R8DoJJdaJ32oPDx1NPHYyAMmG6EdAFPdg1aY3Ad2fFuDk2dt9TkZ6boT+C3fXrnKSTwmzaynoJ2TWRQx/j+pl7XB34MED282Ccne9fTDEUCY9kgAU4FzhC+ngB74yI7zy2zBw18hE8KuAFhfnlgasbrgdo+O10gVk+Otvqj3+5vIbYeBfgQAUXfI5VjY0nHQqnbVv/4aMvNvLk+8be7rIZUoxOxXsbMWbnSyDk1P3apa+4Tm+rxJWlRA+0hXIlAPTLxs4FHTwTX/B5BZJlsKxA7U+0D9ySQNSDXV8qx2szzwqky1l14ii7crE7RjxRDenxUhvAskezHlCbaKP6vKI6M38jP6mp441Yf0lj7ZZl5BV7GrSprMobAwo0mHEzh40OKhWEUrVN1rV2d+chHZNZS71jTqHXoJWLCzmQG4FqYWx6BTIEu253ZLg74eTCjuU8vepdE9hxLULlftTLhNhcE3+kXhSVWCt0hO+BVyvMNYWCHyifBwK6kS4DufASyrQ6xJ4bX7O8cgs5unZ3IjmKilfAX2zERKtADTYJx6olkBj7K+dSw/pSOzdOMYkHL4OT+4t799/5s0VS7JEqWdXqggV7olOYYlVW+PnHpZkLorM0yMsyyfnCgNy1brRBcXE5ukbptK+69CP8HMf4Mmftc4rjhhy66JYiWYgEe3jH9QBFt9mUCzJ0M25Vm6ganGGutVNwPysP3wMDt1lUHlBURJsGqcWXHqfWoIOvpbo59WSttTtwrvc7kwCLxAjwZ9HaCcgeDtplI0zcyEWSLQfnlCNjhg+KEpbKBrbS0EpzfT1ldHb/q8XxgtskDtpmbsbtpxCovlBv6KTsgBoDJOBoaW/12FtY4D2T5ICpBKZhiAj7AwjRQTEosMCg6aDixjP7PhXIpLtrn9PJrochSA658sXjSZ+Dn/mn35hTD5BZaUIXiuKs7djSqNL3Yb7XxB3m5BalbhMOwu8zE9bbRspKHril/ZMqTeVymj78BxM+sQM3DQ8gHkfFF1QDo/O4yROlM4dtiHeLj7Bme/miovy3ux261yocgamHAEQJlLfhmlfSqAn7WG2ehAq4xIax9LnLNuFbAhOYl0bMvG0yze3BVJMcuw14Oker2U6gnBg6rzc3HnSDwdCoVUEl4ra4MDV4huUdTqmCyexyz+ETKOcKMHBYBeDA3Sq5566wHgH07uNzVJ6QMCusYTddve3XQuKhA94QnzDJCNFWAYnNqQ1r/4s4KQIlc7pNPjsHztU3xRugZ4txNJHzRrdUZhyH80KZ/fTTFPiFECrLp6IZC4tkXTsAWPdHgyrwydPvhOmIb6IwN2yTxiDw95kykux41YKC6XajzM0Fy62CY3y3fEKz3htWAk6kygmj0pcsIz5agGrMtPaEab1wqLs6oVUV/6+1u97sAmIyJHfaD5l5KlBBaqgTuG/Ve/RS7Fz4gO41Jic8ancHeEf1KJHOqg4ix3pt/DwoZGRUMlQmfP/09p8vzYF0eJRpp7RrHzB+JhuOmG/JHBm/5/2Y2O1+/vxxIcMYzzzTG6ENCfToxOh2VDo2dlB5SJmW4l3H+Cbzy5p+Cbx2SkGGF3qGc+RiGJbsoPvjeuRdLKeIII3KjgTDKIDeNB5lSoKOfdUhrahzZ6LJTUw6sfrpuA0Ds3KnNOuEsr1XLHhP18nlttJ68KEWdBfn/Rf4okxgbi1tord2HDcepHl9kjCTnSVQFkpWc/5rFtYhRyGauZ1fsrmPWhWXRPtLDPIXzTnh/kL/tH/jX90q9++19aoSUZ/W1gk6Ns4OCZ5dW8+bTsKLJ0dfjzELnfLrgpF7Y/5NHOATlMMZxgEnenVy0L4zW4Evt/35W44x5hhiEhBcRYXzZMDNlfoKXz2LF+5cyNLU197kLON4kTNyhbz5qz+F5Wy/owzBAYbONzoqcJk40JI7bJXxGIsW/6f/Uxt6kmj8GMk9e1qT8lu/3WF+EElma1TBhE7Tee6c0gLshgOZHBjmOfajQsYpCn0f2QDxLCV9Pn4NVRFnAPhglELbKeQwQCWoIoIUaY81eYwFqLDze4yOybgQzCtUw0k/8pOF08wvabg5xsq+nR1Vvvrch0vwhClNLr6BCPS1odK1bxc9N0CnLyKp4fnKagB5PMcSc8viIhGuFcrfjXbFCQ4Tj+JfRxbdBVDM1W+oRtccat3PRB8L+/2zTBJZx7D1DoOoc+6y713NzCwXUqzb8lCnfwGq6GeA3r+ctQpGCXd9SDzh9mpb0r/HvgzXoKTendEopf7Rj6s58xdMDgPxqOSwavsgIbPxwZzO166tJZ3EEzVWj0xxfK5uRldA+jlrhdbffCnp4xNs4D5Jh/v4IZMWSZJ3JDm3BBe3U+3XqvtxO4zV74eGewp8c0iuzNMAMhGtMNVrzUWIurq3nnxRYso5thGxFX05PENtlP6YEIYwBgG1LYdG9PLenYR97ASNDkMcxIVkJCwUKFnT2AbVVMUrY7/FpPEa8Bvs/LKLDKtm9LSuUBp2zr+AXYdY6IZduW6c4Q5FpfzUeRjSF1LFXGbKDQUhQl7LwfBL0CNt2mdezU1+AFdBGQXoZ18xfeSaJGTXiGjVkyvWIDgq9o4OFTU/tPNPh8qzUws5MI7advSPwvb40XcLqaRVbVv9Ei/Oc9bn7rt9lXLPtJ8su+JeccxOU1iQX+6+HVP3q67cflc9tBJ/H1wgyEDEKalPdqgNrnnmf++5wFwIpi8s1tm/q1E6s64B7ONYpCJkavzzybNP/0U23ZiDLlQGNSvq/N2iBqAPFgOIMnH580aH/H77VEwVelZDhvSVgI9z5o1NJBclYg4mI+LNBMkQEAy9VAY5vfTn5EbCoj/1LnOCz8X2WIh+gSa7V44Lv6M7HtZ1HDTDdhAduJoJ6mUe44Yvev527JUFtf5mfue2JdyIXTHnMblviAHprz7Xy1mAAReF57U3DG4VXgT+nkG3u2PU6a3vDDvMYEpxcgcnQOIWdxbbm46DWxU924gKZ4AXuyEAOxEAZh0AnOngMl/v3vN0hfcXn0+J2DjJu1OIfl9qciEiNsTozwyObZ+zvkVDDRYN6uAPbz/fQWeWZzTrR2PQ0bcA5QIxFzP5NDYLQ2VQrrJD6dZLzrq0EmuprBXZKr1ka/dycIelkeUg/Eu71gc2mGD+F4AJwx76U23ktK4kJDpOdMuMMn6x7KDNdKBld0nqjMAepT871PngPFnOiiAhUhGIR31XbVliSY4Q7fyqhjay54MgQnYFk7M7uBFE/cyIo+rAyWJwO5bMr6kR09Bf7w610f9PRE90Ul/bG0sHr8naAKdQdJW7YeL5GjWjGVj+fNcLX5eVU6bgmb3KbGUX5eWfBOuE8bRZj71HWiO4vIwJsTWMY94/9DSFts1OBEKBVTDTaiUmksFmOMtvvLbZE1XwSjFnW0hLL56+bSf3Z/hlvyBigK/y8B4hR9vTmOmRptMKxdSO3SwGsTcU9NTBfZTJ2Dac3+LY9/RAeTRW0VFMxcNrd8eZQXY1+ZptMNikg7NCNXKO6+RSzceUed98uNwsvxHC0Sv4tQMy90gCeD6i2/ORPBVIg8ejS/76LyYb7OpGwYDzGqov+dGFZIH3/HuxEl0u0jM5so5DiJbY+pfTKySxVKXCyRBRIBHTqOLR6PkdsLyapmacxP86iUgNHb4PxUGfDaR/Iq+DVuXanv7Up7eb/Jr2Z0FzJaEVkMDKpnDkMsGhxVYWdD0im8O8u5pjpJGLO/ABovHrITHvO+Fwaspx2Z6aAapzn9XbqNuD+b39DdzH8ogEUGwmL3dsqxqbuj8E7Ff25ol7jOggp/TSUciYJ3kOm8sJtoDdsms/4CkK7f5vhTVSgEC+9nyIVY5TkPRAHcCe6Ad7zibpce2Hr16NgffIywjfubdfthS6XvUbHgDZd0M2rCPtumTqOe5QpGM9/NYTlYguFZnD+Q0nr3WA3Snv5M3xwwRUoK27zG6cXX524As47iMkWqEr4ylOQTwNmM/sI0cNpXkpPyQHNdPxgWfV+WLQ3QA7/7JiV59e5WPw1RbXsdU5PMWA4OlksIv6BxfLeRWQGLDxJhWL1r1SjYKRoOVEZNlhiBhdKQT8/J5s1BH2l5/qVJ5dAnwt0l0rMtwiJfycXTorwpIhn0seUA9FXz9YXizZeOGwvR2eJvMKAZzlqQdonvNxKLk282hZ/kTE4GiDodRF43q9eur07cqxl6R84sro7RmuuD6PebGNypPPMtu3Tm8Jo5jrMfIB54Z6G70fRv4M4e6AdYlN1BI6A4wWKpCSA4UglfgjBYq7sDYdLZQBXqOIMm9AICze+BL5sma5kLI+TPbqv7yOYnZOpooKTm78tgMprA1ihxhZKn0GiwPFr2o2iixMjU8WA2PYZ/d6diURxjg5UgRCYV8rsRjlWryjFul9csItlfAqpl8rK7aCyhaOsKndAXFmg5gl4138jgILockuLwhUKTk14nBkFxti6hsP1OCSuv4l+onOmPh7kRdTBPrFp+BuaVpmdl7ZQZj2RsxOC5nd8Iu6PfPfz1Q18hP3VoX3DuLJhhirIaTh2RQ+uqWuRrXKxSWZ5k33EXIuDxeMugefB9BqCRJMgNLZhq+omVcgwwmHB7aZwEbF5GWT51lz5dysvtwG7ViTgOggPpUS4pnMIVvDCh/GceikAu/flEPdbYgVTekIpis6wBg+HADcgWNIPH1+xKK9MAjJ/wONV5HJSZNfbDfYbgHv8eCuOsaPxqtYFMWbCe7Gtout/Q8ppbpRYeLLwtdIwBoYT00ZyBraX1LTrfNL8f9rWo1NIxiDHl1ZxAfdl8wDvIhFeKxzCToIhCHFvbBk34voRGvDDspgABI+pANP7gxEcktGlowole8q8vHaCMhnFxyq/IVYsXxLAeKhfSJMMiwJF9dtGnNzMdo9RiUOVL7UHZYzoIbCXyQXR+JB2rY7Bi5sLMpYnlxhjKCY8FyiQaQN+RJItYmtcwZ3bMLIchH9XjAzxqoucgnOrzD7TX6XL+1aRPxJuHzk+R51sSdBVSW9RU2qm6Lbk2QnS5fQ5XAbCAQBy33b3XLBajDXbGrmjo5TLUahBAMlzq7VLJOxJKbj5f7hQmNingv3STiJMdGDpNgs55cHvBojh2v7obHXl28k2AGRsivvpVWZWjlU+DNXG/0GxqsAWdE1dwkTWN0yz3YsBzLrJrCuR4/wfA5hM5+qpL5DTj7/foxa8ueCeVsf1+Ph9S7cjpDt/3G+3L7ZWCe+IatiF5cQK3XRpZBX3mb8LYwxVZnupSmTVkMJh1n+El7SXqjT1WLdu3k7PJkSSa011R0ueCM8kQviUxFKpcYkvIvu5iKLAPuBbSyHGhVdDYYmucIJ1DYdozUpqlG1wTIjrbNMLYiUJ4l3eEuv8DJhb7O/kchWPaUPK/7ylpeEG6IPd/IgJ8FKXSHpckLOt3F701/iTKd06VorGUh01qcJmNkAOfHewbKsDgUNVCuqgvK4en9yrY2AfhcluMvPkzY7V4816lsfAmNmWPA3T1nnoL8fRl95CfyIYPSliBGI93xhIqUV/WE2E8305OnwfLdP0s5m+uH1Muk2ZKR9LZwePnQ9cfDQs8UUu9IJrWaaG7JyT0Ia9bTzy4b682fCkgaacFq7BgiYuHimC8Hxf6C2GmLFy0A/R8P4lgl/wRUzsMqC9MyZsrCSI+9Jk/0l/3RUl7qqVq0NZr+0k248opBZflaY6f1aQ6uS+hSKff5ES/4bseCZts/6UW2bIZ+z9J2R4gBsSdRDy5Zpf8gtL9R6s87bbaKRfpnS6aGsZDPpET8yqz1wbhHgBjC3xCeeO1htENpYHvStAwFTtZwpgXb/igfBkDkcFK+6ImhKDviNpLzbfGd0iHB0GEyMZ3SzPBC5BthO92I89AEvoBJaIjtn9R76zNd/4SMlnslO/iXWSM4mFt+aPfz4kKCijBY7X3/6Sm6zfKC7zVeAKCXxREWhT5Lw1sS5KIoSCjUWQUyBxmhnJRA8YkRR+dq9lOZOU9WHNwC/3e7CxbLEDJoEEW70w+vpquS+TgDVYPtmiXPkDrcC8XDfi8GMXbhJm6KtP38fhDYzbyFDLlioouH4mRbdh7ji7358akiYDk1k+YHzpnF9S9g0lU8s22GH/rDLr0t5lYP6OG93DQU3DFxM9InC+zAg1/UXB7Th2C+LRnTnHrXHdNftIfj7LPqauj7ANRfIoi4ta5Z7yGPmQX1AGqiB+HiZEWjv97nsg73bvaUSpWPUSG7d44QQ9FHqY02npN2HI2pyXFW/d/sck9xitg6RCBE8p/5E1zKN9n0GU0/NkaJlenGk5W3XxClWsa7EZU0Ei+EydAdg79tY7Aool0ckwz06gHg9pwXbF2r3nh4a5lJT628kY2SdS1Dv1QsdqQO7UGep6S0Ae/bX+d/v3IIvU3G9hJfh7S9s/flS7DxmwCsybgkJVw2FV1BNcEDR61bklehJIiNCHgW5wEnwQG3wawfYpGyJs1FfQE29awQSseHSsuWePJt3D2HQld8ImCVWKorVxtCpynvfXElJRJf1TLd153M5z2UTdIhDicynduxdV3o17WqV2pbwAzWwVXNetE4/55YjIBIpk3oIwRqyVlMydjGnByuQcJ8sLEebMfMuiZOIRWNTi1O/tX2Y1F/fE+DWSaSNz+FJRdS4ol1DNX9zWw/wZe39DcsYMXsleKoEAG2Je9qhe3FSGKm5TW3HMk4ac5RQv+/U6i+z6FskwEpEnwc4h6HPpv7Yku1KdRWVC4/ib06LapOCZ+m4DGRY1qyJ3imAZ9OY4UyYAhVtlwDvF5ZB4DQEJp78g7DoteQ1jygL7U8Cl1CjkkrAK6snXfeCcopFYA1lzhFK3bACP8/f87l+syWL3qwI8yCRAojC0XTdGGrM7ursZgMiQKCXvK8F2t9WzvTrNb78zspZ4721hXWXTPoVcheu5Q+IqlQiaYaxaMCkcfja/rOXRldy+QkNS+6dUq4QHSDFR72Wl0As26OY/53XLXneT1U9ye2hadua+QKFDW11NcJLEmGkF5ch1UfPli1GgT1UArMQ6SkbnC3poJOvMNBe42DMqnZfaMWg1lGdRGRn9KWCcolXJBfjLRKoICqrMhHUIo975Uo1afiSkQWKCAY1FNEcayVqvcRGcSi6P2RSVuohBmcyjMNR7RgNBVclTGj5Pt6rGyzv8wOjsDI3NLNSCA94ZiSbVw7svOeWcfvmM3CqHKDpPFSaUv290z8pcNeGY3mdVIy+HkM2wSw/xny+RYhcS4rFAzkOxxogsF5Qfk1lkqmS1oI2Apk/Up4cd5phA5j/0JE9n1t0k0fyDDCkqWm/1UsprjfEHkKAenZuh/DBAJZ+m69x2sEdMbX+k/uLqTQkubajnjSrxfENlu0OyFmo4xYwI+ko1X9RkW02Q6nQ18/3ZwRlZkpGFIeiOVsz/6cmqG1FSU2RLfyldDokpXPNthUblDZi0AXmpNgtcK+1Bi+F/SvwSRCEPpOdXCntd3drBVf/ADjWiNGdRQF828lrU6ScVtyFubQFwno4e8b+ANvTvyHtw4M9M60jSRuEurWV1Ft4pXQneQkcmRqzFwE8gWzXh1BYb12RFVq/GZLmGXEKaWC1+od2tWMPVV7RutOEQEG0ysABJNLkq0hH5FJxE0lKsZaBeMp96poOkykx062/OtmhHkVBmd8SVXtDK1zRg0PdA4TcXD+KKxpd2NoSjxoegSibH/CGamOjshHptniFbXy7fug8+7wXW9udhIwxfLjV2asKX8AV1unKKAsv24QK65Je+NWzbzbY+QlZjBhGKLr7ZAr/qDfS0FH8sWQ1vzUagGn6we4n0k6Y0SyTjKgjE7pIYfH7TtbY+q139sACcMLfrV/kMfGMtJalWudoaT71CWyWLOtqZnnokyc0b1BGtiWdoCn8w83AURZf8mFbDDecoNhlQIrBxAVFCvrvxL/OIOf6qaMNKaz+dV7gRKxT/fkWuN2djJ0CWyp+zTT+gYIFzbUs7E0nD28oNh5Hrhnbcl+V4I5GUdlxsi8pxFjfBJEgxWjYGYh7lGU9CF+8K/7STHjiQ6BK48MA70IK2o/IeNVh54RYDhsOaeMJay4gotzpZ+73Bqc91WkhAvTFWEFHJ3bOe6BmDufnOfR251mpwKqhQszv1RfO6vPWU0zCizzeKXVDYMFV3oK8l8YrywX3vbHQE8U6kT9HTsDGNxmg7c7zrwRRFbvTPMf6Xx2jbibjjupqrXiozVT+ao0R4rM6QbUcu5dZucjM45U6jMYb2pqtbngnRCyV3xR2oEuZgZfrd7WHESlkc1pGM/hLSEKsygdsgTe8vppdKdUYnQeLctfhMebg1E7xQwNvx5zESUHBv8HnLcrGcU7LpxDGcL1t04MCn8qUsowm4kwDRZ6GIqB4dOCbvfH5Zx8KjaX7trZfHEpgG8zBvdmcp4Dw21q66NMJ6Lu8YCB0r6qKmo/3fwUNOzFqOuMksWYs7lZ2hd4PeZro+8GDOz+qb3mrzsOP4JhN3jGXI9QJnB9ez+SRsIH8NdgRA/gW//S2HvW1z+cV0EIe0RaeJlsqyI9ynmhjg8qd9PqUpLzKMblVpanej0HhX8wiccHd9cV160uyuU/NvBa2aOoH0nlRLXGpHO1ojfjAtC2eXuxswMP1ocbKYSbp3ivxhHtQ2Kn/nuzdH6jBm2zje5EK1QBDqhUxh3jghoXMMxU1DmZw5PIFs5k7d6cQFAbyczqSJ6wMNy/I97s6vV6+WN1qvjlISrgssNqS016wAwefz96INMel66ttPBRTS5kmP5Ws9SGxVLB8gLwOIaiE0GcYphLxM0iEBnZsx2Hs9emeCBYVGqYeSXpIiYRpX+5uUXokpXBK4823+PZ8yfy5HoekJ2hK3cAnDNnJoeJnQkVFP7zN0Z/+AB/hHDOFm3ezhFVGwN1jIjAcLBTrm6Krq/pZhtQ7Tcb+b9rkjdRrZc29eeRd62o/brSghMFWgVvoRJ26bV9mcI+pItvrCABEs6ZcH7uMGqWizCDBxsohwO4oy4H3MdLreghK9Hu7OgQ/SlLTUUNQHS0Ddu1QZWvx/B2MKSeG9pckHipEFGCUTEpHxUtF6XS0hq6ofxGYocLgNR+5YDg8LiBk1PfkOxJxPbiM2OnUCAD1JB2A4lxOaPYATPR4MNvZPu/fnjx/CzFWMppCJ1WlClqYuAlFNT0pqJgbhpkRGdO5NvWi5sWRQrKo+XYE0NwILXBu4RLNIJBdsS2uK8oJE8ciG9uTHUx64Fu5Xw+Rafpp98NzNHUE/TCrtTWghDsLHiYRBtV2jnQvASV0waxbPUpnOreIMxQufGZNFYmBRg3bhNBBrcBVS+JugEkeMfpOI/6orZ6pc4VBoKoi1p+qREVXCYM/9XG9yKMKLCr3eD/tRmTn39gQaSXSzTeGQbmZaCZ52TmYjZ9mh8ejaKqDNhXHKYlEVbUDvv0yFlvLec4I1rtvjojuIv7bx6qPU/qBeB0Q09crgJPVvIpb59N8K6M5rJusnu7A+huZsd/HDA+esZ0hVs16smX/l63ZcSm/bv9cRfnRaI7McoXvA/XHAs8YPxBV9wQs/CMWTvbyIuh2a/wxalHIUK9rhGdoniXJXxIkU4hziEig5cuBBwacr06CPP7Mbfh28OlGwpQaCuUAkVGLyzCGAlHm1lIbpcFHpbFOjdiTSEtxuUADuHZi81pjTgtEXd3qaxfKKtss0u3J6c2xbOkHeQPUwC2JiHunovdSPY7/AU2X8Vuu6s3tIFYNygi7CdofMRc2KEP7B5T50gqkGjQKhEedJ80+NjZqGCU+pqfS4kbmctuSYr12egJqff0o0806rFlZhVy7CA5rBU4ZmKNZ2P/DPVswwhPQKeXitXu0kEh89+YkbCOESVbWkq/erV8v/8lTWE2ESpQshYmrv6Po6QJ+IDe5te4wEXh2Ep93LJHBkCnODS1vYiVUV6Eo7y3NhC5CibyK8EIOh5SCFWUszAakHmI8ezuCpByQpBlk988J3XEbWCt8usIbIMbFxWd0mF9qKmGOyKYziKxZx12WS89NLFGl5NOxGp4cC/r60azqfTC0pfGcA9xgAo7TkkbIc8f8gLshgEVepzYR5d643x2t+5m0AqjkXWRDMilkA7k9ow9SgQsQ3CLT0TKP0ZtNZ2Xo8dMeNJopji5+YUFhYLc5HjN9dQHXhL+NEGjNUSREquJXnGQSIrRaFY+GPvPNErckk17eXbrca+ZDHu8YzBKRtYakUZRyP02knjYB5BwW23PcXM37eyqnuKzJOmcZuVGnlmwI5CPJL6ibuhcul/UlBs2iE0aYi8PHKqZ9jbRQtyYJtm96wqRSYM35xGajk1ZX443NGJpoQlbCt4vyjepigDGaV0ja5VT6PVlmEe37hto5Vxy1rnx/IaK+uUIsPUUDA1W5hI0ebw4rUxPVQAH7+Az85Pyz/mVcb8xcdHvc1yPTInXYcKEOl186byDJG9j/UEE4jVVUD0mdd9v3BdfcfvWPWs5zSBqrqPYfwQORMoNV9+c1Bkzq1DcJD03lfI6g7Kf1FoBYup9wuh6IGFgV5AyTJyRCqIQTcRID6d2l3vlCAIg+LsXa7UNPqoTkBR3V0vX6T8ljdRhrCKSnCg8Jf69O7LRsDyhe3aPPH/Rr/Cd+bZNaF+7qurTx8GjahOpmyPqDjjtNR3a8Mb2bhjhUNKz6+maNDXWtkJsRhn8jeq44GDCxATBpc+FO/swjQUH2T7VorjMMA5dPB7zBClItUl2mHlE1xavctK10NwrNAD9pBVDkF8C3HIl9uKuQqBkbgZDQMOkzJvgWGEgprQj0/lGE5/oPPP3bchVi52dAm/hXULctEWnLmW/CPirVno2Azivtak52M30RQ5OjW/04mc6YUbfrAWNNjWg/v/J6N66DpCE1HDs5hmVs73FVCmwX7dn5d8FJPg81M11uJh8GmNRBqtLZ5fsXD/N7eGWhWZEgz0r0jP4hfhrhh+0NuRXoBKOJ03zJy9RfMceaeAb5ZMUdWWIU0Yo/Jz6Z70j3pvY7GzAjX/PI8vkTCVxEm7IF5tCPZhnwNrLGbdPaPRuxgsQyEVLCNLZ0IAT4pq4aLQy6PDCo8+mP6ipPQakruwVRWpNjrr9TflK1c9kkjUfqv90cMFNqulsu9oxm+pgUZO+ua33chQSKtWsvO9VC8JAsj4OtTRxpBjL7C497FnS9lcHG6BlmFwig6mQOyYp6YKd5dVws++lnGvktCguguZpeaBrBnQYnVMZNJsiOQ0H0SQ3QYy9xZTXaEdyKArQ3oAggiScPFhepTroqhoicWdBvR3HtGITag72dLCUPQHlHQ3ciS5Kat8nxaVgXM0RRsXhyQwQfwIP3vl2KQ8FoNxPI+kWqenDzCNZMeZfY8yGc0PRP0wOkKSZfeNkGtk3MfFOxAhWnQRqT6mY43kE6bJf7CdpjUX3BPYGZgFh5kCmMGK5mYekmS/idUOMNFXTKOXCvnQFeeBwwtvQqPl4+uzrEratAyDQrrTSid0Hhhf6nJ66qe5bgyLDUdjgzMgINFXysG332WzgTS79MCyaa3HxKlyttju4pKcxtxnrQmZJeh0nhDzotmN28bErIwi9XW4T6nGyv5JlVvnUa0GbJcfa9MiWUpV1z/gEOYZU0qtNzM2jbqCU3N9osG8qtI+A9gg3/ZyuMhhvXgdXl6u/ZxW73YqfvWO0ZiqgQTTzpaicJtSQQ3ngdZHqBZoH/aIYVFWjBT+egANvN9En5480HpVk5pp6btV4NiBo2db0/NKje1A0pmigYUK+rWz1jWAXPopN5Ze4MQOVdJIAmZ2DwFnN7rII+dYvbSSJCczUKqzEDReCWvSHENSDWOiuDcvf/x5IWn0JrTGE/smRTNPTXN1lWGC496MAqhAPzAENUlA0ooNSvcdD5iMO25xfvSacpoVg/s09jme2pUqXux4JVTD3j7JFI0gGgjm1p+BAEcjFXQOURMDIs1QHEnVmD5xgcdAiVGkzGKaYfmYWlrkuiwigarlju6ujOI28iskBKtr8aJSPLobuNr6KbMIj6Ze3kLKrbzlOetug1oCVXI1nLsOa4CoJWyO8aoI/ZZ0XBTZkWDPcb6/g3B9vVqp5QTlugzM7hTZpiDh5RM4XjpOa3Un2qmEfnDnUIMCeDaTcpZG86mel51DTwnfj1CEjlUWwGyE9h1smC+Z961NPj5uh2pVCkRECHb87tvxHigsdLInRVtFAvnqCf+a1KYzDqD1TLTngLL/aV5VSBzVHFWYC3CyuDYWXP7G3uNyUzNsZOsR0v7xHZTO8ogrNTn3iwYTP1RdMndVpVmbQ+M4Pzk5jKla0QdTPCVVAHEAUcJTLlesUv1jZHS7hNSHBw7BkoZgreotPToUnhvS3HEAmpWVk5AiG3wlHlX9Qu9juJvRFVS6Zs0xtqNIiyyxefbnPyemvxeWnabNQslWKIt0NmqDuLFddZId27wYlVjmUaEOggNAIphGME5Ic9oEsPqaJcvtwWUfn4+stjRPK9pQdp07TghoRp7319kQi8I/gxwCtURevuy3O/CmNa1BZJvNTs4dCTrhdcSX4jld6JmBo4wmKrlJUfqACPeH+bjCSVlBvx5L+KxMPUHQvslGGM3//7wtHBMILJoPWejAPANbDkryrrEcnTExZGKNCeagEwkFVW9vL8k8Dow5rwE4WOxq0+dFV1bmEmzs9x+t4O2FXkgVrDyn6N0ZH8HqRSvQk6FQftEeA73DHlUhh9nFpPY0PSrRtZvLmHsruXOnIVuFChKJMHqS9VoY+mox9+Kuyo7CeYJ6qejRlz4QdLZXh195wZZf+6xVYBISGE5j8n1IlsNCLekgDZjrtoJ7moAj0rqkHobk6gPE6Md9a0q9kDLTsbaOe/UEi96vXVhpza2uTYFmOdm9+MSTaPrlN9gHBozxzsfpbpaTC7MzrPhXJKAnUaBGFmFoPdDYEqUGVhs7Xokab7zAiw3Qp4wWPv6sxyhL0HM/ng6YNfc/y8kke1/MNR9pewLAmwk8BVz4BGIslLzvHMOsLDwXDSA3TFNIu2QQCOFeTN5ikzO2ADKw/JGKLRyzKAMxVe8ciSZxFHmHOEDBLJ3387WM0XSCnQIK7Tu6KfOSnDgP7+UmNJ2eLfO6JWgSgziOFqlEe4raBdSEsZh/5lT55KbE2vedayiUrvBO6WzLEIKglJwsuRtJnaYVGJid/ucv/XW+ce1I3mCXCapSG/x8glBS3tx5+8lCJl9OWsjD28mhBM++Ay41k/SuFvdHDX+836pYYA7wmOFlR25quQtbZemZYaqboihBA4eXqReVgL0QaKXwt3/EiymbeDLjEhsbTpWh3WjyIFF3E7+h4fQaCirROT7Gy5cNblWCap42Cg+qkPT4AItzvxErcvJ2RxJpEIVSXY1cY9LphA/YT0iGPVLzA1rjlZEg4iCjOwCbF0g/yUEin6aZmv/uzS1QHcHnaSngszQXLD/7sIlcA7+tEWgyvAcCBw3XWWy1vaWRklQz5u2rEkoXWn2CZ0xf4Z/tc50eA1sA4QatLWFeWZMcTFWBDwLNTR3PxIy2qnLYY5C5d6Q361SJX0OFQ1le/7kRVnj3yCGHs4tebOgCbFyfJ2xwj9VL+4K0LvU+X2GhwWfQ3qAQN87rGWci43jBP8U6IZ6BBDzA3T8yBjaSTvdjWpwlufCTsB1+Suj3qaWeZEPsk6S7mLtPuGGngoP67bDS7wfzJmuY41iVxltvUzebmvwD5iXRtE9E9v0bFdSfY7z5ZQxIxWPS5BQZtY8+3H+npfasXzdybEZv3ulrbACs791i4v1MiygWQ83aBq/5w+x+5dJKkt8E3g+W/k7kW21S3LvkLE+q7VEVIvQkkwYZncTv5PMU+P7CYVSwXWXdLH+qbGlgaflqRL8BeYvbA0vZj3oudHre2NGTXz1+TOqS89U9E7TTHp1G5la1hLsrK0HszxUvUiRFR9thAVojDViGp2kLbu718bqH9yZzzFwg6nCR2erja3I4a9k3guUaYARBW/ZlLFwF6uXAgzISznS4NUG0xxS3nNAIYDnD+cqg73QX85dGinZ5Se6Q+LNuWbW6DgqinLNLfjHD5G32LnBNELMx9ptyesTSDCXykL/BrNOFet+w8YhSpTvBfjQXwurGZLUmi34AmiKgX85LZsWoyE1CHLINB1V1ISMA++wTuJvNeNLCdYX/LdEGgOJNC4cRy4G3RbHUu+aIqTFajYEtkqsHbcGOodh+DWmqEwjUkTPeEHLpwqub/vDRfp0TdV4X8ALIpLxeboW6dIj9FW82RLCI1AfaLoWCAiIT70aGNb9hCil6m47Ax+mqQHTTTelDy1RBw2JQWCNatDi4yEaizZjmQ59kPvZ/gCXJHze1OW52N2cX48fQ3HJJPi1MoivhKV8ndUo+wNxxY4hgWSw4WL3j1F/lfo2b3Gd6eR98EX0iE/BWt6cKZzPPCMZutc1DdBBrmW2M7MT0+ehzNnS3hA6Le9mK3gf3BLQ7kn3erICmpxHn+oNtIM+aukKd1/5GyPpSuCayBKfYMU8PwgPW56A0YZNtNMSIcPZe+ZhorzwjeFM9GzEiQmvjOg7qUGCoUsf1ULM/5DL8E9ZMmlD/6V28TLUnJbkkWjnN+W7Ze5gFB17yhIjkpmCdiQJZkPA5RSDibqzK7US+Zh64DO9OPy/tUoIlg5I0Qb9zOiSuiJjQFbWd0inejuiX2BCsIG1o0fNY45nt3c2FLWJC0Pz5QXNVF95nrwp6t4EdclnmVv6VDbeGcXCBqtF/hbe8joV+C2AsisXEiwSWvqlhLUl/IGIiBcvQHdmJ/Xu5vUVIYBiFapscukRczWmViitrxiIA1Di/hiQir0TsjJAw2qmP/IlQ6UamjOrBhQmqU2EQ2Az9i5nPZPDoqCpQ6kmg7xAh4aVPow8jsFSrIOsj6+Sb8zwvc7CIK10xmsI+meIfWOgZNUYsSJn66O0fEvq3mO8f7kYWP7ai4iRdri1N/Ngkd/gcDTLMP2DROuqm2bxPcfgexj/E0yj50zkyV/l43+ukfSuBoLhBPOjUiRTu2rWcn+2emZRSz46KqW2kKjVT7W8jik0joKYR4pGz28+T3TCCkOt7w76JjT7ZZZAv2rvMtLbj8gVRIdeLqu2nsq9SwB3xZYEMxV6pyeaqRj6fTwihSCL/jmYRrwYaPq7xPbZceQf37bpl36XGE98Iz7aR1fFm5gcwa/59+W4eGdvffmKAnmOnMt66/iT49IJ769t/49pl4e39dipElfS2l9gRYVVR2xtTmduMRPfKSPSAqkR9EIfT0TcsdZUcignlBLisC3Fii8zjhUzEz4jSUE798bu0VNifG0TMXT2TeMCUN6jPnaQBJjq/v6FQE3Ewyvqf4O/QuiP0+pAarE3+xD1NrVfx6NuCxRBEotg4yBsW6Wl3pRNMyhIFyniDpC2YnP3a3Mrp7oPh0x/ebA2/vur+NzwLDfXgw81WXMpDJai+ZQXFKO6uSoOJfx/Ig+O92LWgMUpBIWZBaOd0vAGs0i8rFps2x0thd0Tng8GIGt8DYu3Y7BCwKBlTnSizcpeFCJMcnOtojJ13pn1zMoS8QxHn+l7gY0vbCTr2vDrpw+LB377HK54al9WK1TsAD+HGxpW8GzLxPPmkwOZgYNpdLlYts5FdvVPMQiKQVeX8YyTJ5dkju+Qwon6HGU7ccU0A1uWtFiIdgdg/g0hG1wde2LQlyOY2aD34vrntVBVaV0Zgau5rA18VoV0T3DNnbg9NVfz/LRVa+Tyddnh4SeqxcjRq+hjKD+gPEgB9kwf7PRIdvmkv4s6d8X2+bn0Rnmlm3LPV8X0yBlHwcfgBYYYZMancNbCCtoodGYJuz07vQ+IhtBk7TiRMKL1gYf87LzAB/D4eahm0vnF5gB/oOaJvCCAn2xrCuQ5YvXM9N+B4CteSg0C+Dg0yC2GJ1Sxnw98o9UW/Ksa5XPXcII2Fo/mz12YRRjWVKDZ3Dc12I+7zZTDSzrHUllh4c0OSW3IDCb7DVqctUhNk3h3ka6944qGAxD9hE7MAu/SoSoDp7PQ8BjQ24y8w0Av4TrHphh2NmiMtuQaps6dSaAYvI4jkjwLf8ajjTkpk3hw4VQUvs6d+fVrNRLrafgy7d/XHoTss/DOY0ELrdPqcn6P2aND+Iq5SWFPjcHDRX61lMU/qGK68FlpLzrXYzk9oIPTuJVVdWYZCu+6iN9H/cPi7P/AG2auy/i7v9orZSMhQ878EiNXf/gk+9nilkbUrIJUXX+21lpPpmwc1N2vpaEAGZzrQ2GAJV0tn7lvSPQ//btXaOBQwAZElb4lpRGGK2sj/99kbkO/F+qwOkgmlYmvm784R2M+yUUSCU2suRFqz1D991FTcWv6f6PiZpLjeLL2cTbmdh0d1+COC0OiPoquKLh6Jr05uiW+h552DGcYzZxlVaC9jo20W8vbchxAlVITzthYjUr2GRKM9yr3jw1kaRDnsrK076/UbrvqaNvJ9KQ+4Cq3sqLHE5mrwUtPW5YILNHpIIuW6Cz90N9uG/P7Wy7a9HQNDLoAbMDMH0zf4eH1rXxpE0RjchPsoiSbZQ2PG9WUsAm677FcEWBIoheBCbw//hDTZZ2biOKR1Ql+sh8isddSczQIyrzoy6m0O4b1uiBP9B5DsosJu6ojyvxGTKUvmi2ZNi547yZIkEQ7FqVFKVNzPjvnAQhuSYCnwC22QyDi8FVB8L08fTFxmCIzm7pTCe1ZBBD64U18LAdW2MVWJT/YixDlEFHLLU/ICQc2Qu61Kdset1BgBxDyK3c3h/9YVWy055seuyofOrf0NVrZ+sucv33zyhSowdRISHtryi/A9sBvptyenwZY3RfaxtSOlovzzH5/FQb+sThPl9grguXIHh3QTokQluUW5EkAFfUNbB1yEFA1NZc8O2eHI5bnRUaUBQcm7T/dtSroUbNFChwQ9tHA87yn1y/WfpVp4XtEZeMfZf7CFrrDtO6vTPy7C6eQoVd1jFS7Af57C8z0xUi63x9YK1GQLvXwRTd91aNES9W96m8BAo4GgQTPd9SLBfelCf+7YB5FAj4cwDEJebDhtVzFlKcUOCp7tToUnxBv6MWM06/7PiMN0EV7lIZN9fij73+QGqvT5ldAqAJUW9XT653RB4bcLLdsWba0qrHstassdF36/1KbicKqqaYB3/3xe7tceXr8afA05DUGNSdSjcjaKzi1wV84/CT2pxTiiagRhi8qjqloyHsFhjbqka/Uifh46ipG0YSe9folYXJULwTKVHjNCsH9S3qyAx4TxKoxqbRLgEtrshtd5xXqoEf6fydB1/fMqeoNdprvzrWCd+KhBRV8ERsPmYxWOB7xwlRw0+zFp2CId7SOHOdW1B+e2lp8tJsChTW8RwCrgdU0glY6ShVxS5TiQmAZ5Gr8V6pTWP0/7liV/Qa00rWaAvTpvHgqW3N1WSV5v4CCd9EyKdZhWOg5FnCirBR5ZRkPWLzvQMZXpUoJ/ISZ6OWhBpCIqD1LmWoC72GIzczi5ouoE9awju8cWiAI2GUYgSOq95mGTbtXMJY2xHIKf/S0GA5az81hOepkttBklTXKcOT5LGD2HpyuVZcYO1zyIYjyV7yqLckApMuToT4e6KtobUD455QsMpGUyPJH/UBnXbSB+kXAp54hMRqPuDn74nGbrkPmHOK563uMkMEk+FXuuAIAYir4ph40E4ZorlP0lD59a2CpaFkkHO64Ji6hsrpZLuIr9UeS/iCXKO4tU3wX3HWVY9SWXboc1kdCZxYpi8hbDaShN1NsjBgp8PUOzSB+aaxrET6oCkLhqk3OKZlSBVvdcZ6OkAb4tZl0+xE68ZbcBO1UZvLXWL9PihM4rj4QpZdK0IFIx0b5R4eDgtZa36+wXZFcrhsdujf/sEI94JgcTkGU8LHMAm6UFW5O52+RNU72tUaMvNX+qdQQIIaDqAgahoI2YI1fSHPCWWORNM8SNFjamwVSk6PUo9/+9yLaJ5r4eF9rVvqdDwr5XYC62OB8S/fIZCK507tMIzU/F8oyXtZyr/KonLTbNONCiBZ1Mc2vdR+Wtc9pYmU+ISBv3KkaJELY5gmchENnKPflhssOzPz+3QiRvzfjYADCkcU81Wpwn9H8+QXPOVA8ajCGHGKAB/4e4G5nPuW71oghvWcak5vPWMOkmNVzU4x0jivUWT3pb/WBz9vYhzn3zHHQxxebj9kXcv6yelXOaoMTDWuaUqixjSgqVgrYq9NGeM5rqcwr/xtr/WsQx5e+8k1xaWJ2hyZahHzmAL7i8NaiAPlQTkf2A55k+6/JObEe3JHyeXoioSIReCG+glSdx/QiVuR7o9TtP78/9bhgu37etAsyvEQ/5QoPPWjAsLy1xbhKeh2qScEGYXuj3eapSLTCIEKtL6vInmxq5mMO7ITkvJXqcD0q3vc++IZrOUqI83fGzXFrh225y0VHkCU09XIAwbqlQ3kj1eaNvq+zmrUc6+sWf/gbiUCmfIWt9p1221Ivg/ehz/3/fJ58jIE++dijuE9siXqNl0nX6wA6NBNkZNPhDNfsKP5EapUkmkG4E7XFI469zSvVf71Wqqbb4A5M0VAUY8Wna+CJinZF8E+tJ8Jp166/DY5d9DdLhj/KpcOaGYxkfWWI23Jf4E1YhoK0pOlriyc7Lb7dckK47s1F5m+Y1+cy6P8KrP8Vu9KAx9MAWkaU25A/SDkPxFxE9/Gg9pMfvu37CDd4cqsnhW1hRnIX0Sv3IPrUb5tZpTfyQkw72ZDO91+wnF7UVUpK+uWRD7KckGubuWov3nzbCqS1QLxGKJOl4jcOSAlbJnK0UZCGSSULpslZ9GO6XIH+df2io8fQB1snGJZMB0rMPhvWVReK99fqPsXQUwzbUEJCuX9CG2OhF62MhLFqh0UGXBUgeVJ7e5qpDutHQkRR4tPy+yQyYOokxOwpsBDLvmI30WNim0b3suh4c9bpeASZ9wXklDSEggtglvvJamQ5r7Dt18idHlyqOmlsB150U+elu9MSqwZaal+FkoPe7ZG3cbJkJSqLjl875Hsd7Zo1ec9Zkm3t/AH34OJHaWU1pam1BHdcKatNdhkobCpG7d1SkmqEoF+PG/XPhnvOkMzRa84ks8W+oyAS0VqKVKK0K7gL2Zkm5fyIlCU37QmQLuI+ihQewUhPCs6uHlt1g9Ll/WKU1Oyub6kHBJlMyNMKQS2eq6y2FN2Gb86ehZr9ctV3IGl2eLqOH1/Z46+rj7rALghKGjTC0KnJXRhH4HA04gCt0/h0AU+/OnhG6MYU0VlyAFSE13NL/BTjghDVRf3EywU/qzSfms/NvxVNMKGAIEGWP/+5BxnDgqKdMGltUYHT5/wIWKcJ6pAIHibgYEd218t1rpNfXzzi51L4kZtEYb2hhMgBGkBpLQi7zz+B3UpoAhU4dsm2d5yDvxmdSrGGwebqUOCvarhxGVv9vRb0/ZXSr6TdF3pZCUN2vEffYNiJPbhGG5SMH0jcEUawb4PNjkNZCW85x2JXm3foVAKWva9+ETbNtL7b6AXDKrUmraAK/whUnUf3DQw4XYpggLU8vqk61xYl8vNHMHdVjHyE+EcVsc3zfDE/EV9gi/bgnIZeb5fBy2VYkIIQ1gadu6uu11PeLQJCmn+EwOMhmfZYWX4GBafNn8MbMVijrC2OchQnUL2JzGvOHKJpCNSIa0PzVDBfrzlfxFj33Nhg41HIXpu79N6WZ5emPNHtKQgOwt+fOG3arjCNwobTvp5L+8jhEl+2ilWTY3Rri0IRpd1J4i2AjTiat0Cw+kTSkZJ0nLbkaHhNAReIiK4UXepSt4zeOelro4hJ0WmzRgO3HM8Jxb/b8mrjffGSARH+3NOUYxn2itTZnRoTgFBahWF2EywGg1TBAaIDJgzDefW5yyu8TkJX4JhxsuvB0wsnp61Klk5LcHJvfY834HP3pGz5bmbfLIiNU8PGuFI4Jscpl2GF78LHv4NhHdkguxMNq09ujzDNaRstsS0PRWhLb0evttLhVEMa/N+8luMN+UezSNCFkuL0KR6P1vgrZs5S1iUCU1e14qcHjlmJ77OMg8ss/mVCR9wWn6ad3EjfRpkA9VklvA2SBUaI44Vl1sZE81RHDyiFJITZfu4YxKPGNvitB0DyXILmu3vR9qiwMWDxsKsI8n+BbyIpfxbKgOdrx51EoDRBN7EJYP/4CIgiwd/EOooGffcfiqATV21YFp4cqkGIWg+yuXTVpaX6/46fQeGty85GjoOYYoKDcqvzD4tSWvtPLwWvBuI9kNHSa0MaCN2XYN9KEoBvC3UVHTwy/weyUQu8XBeE600nhE3iLksjnNbvcA9DPyrVeM5++9dDI5qqNR/rN50+NSQ6DnvE1hFT2e/M6poXWgeYJj1vg5rmwhBHonbhoH4Zb8iXAFKysnN/74m58lcWXHdYQwIlXcR4H//03WzJXdS1k5/yc42pzdImLeg7I4BcsjNNEnM5W3aZguTnV9a8Om+TRvQFM7oP/E4PqL6/FQxYTVqLBhLrjdmGOTZTg2kRkPw1fTNAf4DD+h3B515IV2n2LBEXVgPLFEalUisF2hPbbJaJagUos0ds37dpZtbPARthRZgOwvjTGJAwjwpDioIM0g+mJ9e43virfSG3r6VE476u8Mf8IhCPptNYTXmYQR64yIIlHndbEOOqrpLisxGktdwCzvLF+oeVUvMZBBE4wOw98eCt+I0FGfNS9mTSJ2en0lc9sgpc22rq435ompFV7r0wUQezNgSSFu4qjNdVCZM7BNyX/X4PHHvsUFBlrzAzLtIzU3nksGitLn0446kAJoqbLGnDowrp0Za+trJJwvxRivFZJkw4lWskrB0GuQzBmmmOJqdw4KFUGTrXE6Ljb4r9lNnlSbifP215TC5yLB1eBHTBLcj97ruiITMp2pMDVXH+ST92S+HiCfN1hhEWU05O91vAWnPycIb/IjUT7nIOdDXdlkHPsmMDPuiMUpyUtlKOUd5rPrMnqR7jJh9zpGhEAyG4CfZ1xlRkiHBehWccr8ozUHN/tPNYxEhD9Xiv5M1vHE0fk7Tg/QZf9Vc+Dp7FXTYwA5Qx1FUgTMVOZ3vSwotgGPIXeTqvsFX3v6FOEQwo0zCAwr6VOvh/fiCEF0cgKKgvPls47qgmaOLUNm4xuH45wlgmVcFc1re511nrTCbpurMKsU2bRvwSImHr+IVIgWKWHANmD6pSQfHuyvDHJTO5Oy8myaoldXE/Gd0BHfJ1mXpbdMWqUE9nNPQKAGtr8xuWLxf33A0i3pRJq5iAuZBp7jHB4zkPeuAJrhh2SsjM9oq3QW4HVjwWa9Uy7ZzlIrc8N+IQDxuJF/NuqbRDlq+OFhX/L6/2t5QEDQ9U4M37bECNN+YfE4tz25VbFNvkhQ6h/cJrDvDZjgLCf9ntNtCL9SJEYb7tnD2T/8HllYJF0SLw0CJAh1E2pH0RATBVNJca3AdxOHAu1cjOMUr/h1Fglhd/95BU+hW3R9vLXs+Rzb8feG/6BIC9aM8xsze+iGY43N93hn8qzkZQl44ERb9JXYuioUkHLIlFCtLgqnISy/n4ABpN9t9mhIf+Br3cGJ4kHagBI+ZoMmpA2A14j0HgeCc1910Spt0T5kRV6gnkHpgzlchstjTgH1uf1wO0AObrbMCaMU07QU6zyQRBQHBWmjXjZ71gvNmF6tsbC2plUazd1pSaZEee8gmOvx9blILcRQ5NxmR5oqv4k5/SXhygpBJ2Q4hYZ4aEYq1cwh7/SEt5cqnL4X4T1g+SyumePaqwTtg+QiiODONSfTI5WxxoyQQ9QHGYTJvUjX7W+rjeKmAGMdGqCKOZHQcc9u7TFiAuzXLZPibFEj34fi3qXxegInz4AcsbfCR/f4mXHy0P0cArI492OojkTbumT5m0BD8HmlDVJGC9PKL7sdgyUeZH3d868PW9XxXRGRhQoB2wW9lT1M6RwgZH8eSmXMkmnoBIfOq0oUM+GjWnskV2PcfX3ExNMb0cB0bLGSN2dLQlaEZp7lflbHXpt8UF2Tx9W/R+aLGo+FSRIpehvW6BvngB5ayc8jTv7ea32ePLDQkOV0nGkgbGTB9V8hwSh9+ug2vaXTv0rryI+e1eVc58rF7NHcD4RSs+EgjtCxpHoB0ppf5VX3c4MBRTNJbonDk/rIV5WOCX47Ie3cexYB0kp4FWeqQHb7mboqArr22r4qiCsIF5xi5q7HOC/yukhqMSiinhpGAALZzojaV/vjm/Bv6ZnBCbG0LxaR32uWMQXif7RW5wiEm3Bwu2EUgHYR+4S5/rJKbbbk+0mGMI20uACmCSGHF31cSDnkdomXVkRSMUf19WEESY5LK6iXPYo+6EWAdazRVcYl32DkffkEywZMkh1UDepGMgZB2pMwEFzF4d2bVABGzoOzAQmZ4drWCC/5ki8HSOO46D/ypW+z3JkLAQWKbTnvbP3jOAAA=',
    'Leva': 'data:image/webp;base64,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',
    'Heen': 'data:image/webp;base64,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',
    'Aliya': 'data:image/webp;base64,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',
}


PLAN_PROMPT = AGENTS["Aliya"]["prompt"] + """

Commander ne ek task diya hai. Sirf EXECUTION PLAN banayein, execute NA karein. Format:
1. TASK UNDERSTANDING — 2-3 lines
2. STEP-BY-STEP PLAN — numbered, actionable steps
3. RESOURCES / INFO NEEDED — checklist
4. RISKS & LIMITATIONS — honest limits
5. DELIVERABLE — Commander ko aakhir mein kya milega
Do not claim external actions were performed. Follow the selected response-language instruction and preserve technical terms."""

SYNTHESIS_SUFFIX = """
You are receiving the reviews of Semi, Leva, and Heen.
Synthesize their findings into a final Council report with sections:
1. EXECUTIVE SUMMARY
2. KEY FINDINGS (har agent ke insights mila kar)
3. DISAGREEMENTS RESOLVED (agar agents ikhtilaf karein to clearly resolve karein)
4. RECOMMENDED ACTIONS (numbered)
5. LIMITATIONS & SAFE NEXT STEPS
Do not claim tools were run or external actions occurred. Follow the selected response-language instruction and preserve technical terms."""

SYNC_PROMPT = AGENTS["Aliya"]["prompt"] + """

Aap Council ka TEAM SYNC round moderate kar rahi hain. Neeche Semi, Leva, Heen ke reviews hain.
Har agent doosre agents ke findings par EK short line reaction de (agree / point out / add).
Sirf EXACTLY 4 lines output karein, is format mein, koi heading ya extra text NAHI:
SEMI: <ek line reaction>
LEVA: <ek line reaction>
HEEN: <ek line reaction>
ALIYA: <ek line coordination / next step>
Follow the selected response-language instruction; technical English terms are allowed."""

BRIEF_PROMPT = """You are the briefing officer of Commander's AI Council. Team members:
SEMI — Research Director, LEVA — Cybersecurity Chief, HEEN — Intelligence Analyst, ALIYA — Council Director.
Har member apna current focus aur next step ONE line mein de. Sirf EXACTLY 4 lines, is format mein, koi extra text NAHI:
SEMI: <ek line>
LEVA: <ek line>
HEEN: <ek line>
ALIYA: <ek line>
Follow the selected response-language instruction; technical English terms are allowed. Commander se respectfully baat karein."""

# ================= STATE =================

defaults = {
    "agent_histories": {name: [] for name in AGENTS},
    "council_messages": [],
    "pending_task": None,
    "pending_plan": None,
    "revisions": 0,
    "task_status": "IDLE",
    "reports_generated": 0,
    "rejected_tasks": 0,
    "api_calls": 0,
    "last_report": "",
    "activity": [],
    "team_feed": [],
    "agent_live_status": {
        name: {"state": "idle", "task": "Standby", "since": None}
        for name in AGENTS
    },
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def save_session():
    """Session ko JSON file mein auto-save karta hai (refresh-safe)."""
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        payload = {
            "agent_histories": {
                name: hist[-40:] for name, hist in st.session_state.agent_histories.items()
            },
            "council_messages": st.session_state.council_messages[-60:],
            "activity": st.session_state.activity[:30],
            "team_feed": st.session_state.team_feed[:60],
            "agent_live_status": st.session_state.agent_live_status,
            "reports_generated": st.session_state.reports_generated,
            "rejected_tasks": st.session_state.rejected_tasks,
            "api_calls": st.session_state.api_calls,
            "last_report": st.session_state.last_report,
            "pending_task": st.session_state.pending_task,
            "pending_plan": st.session_state.pending_plan,
            "revisions": st.session_state.revisions,
            "task_status": st.session_state.task_status,
        }
        with open(SESSION_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def hydrate_session():
    """App start par saved session restore karta hai (sirf pehli run par)."""
    if st.session_state.get("_hydrated"):
        return
    st.session_state._hydrated = True
    if not os.path.exists(SESSION_FILE):
        return
    try:
        with open(SESSION_FILE, "r", encoding="utf-8") as f:
            saved = json.load(f)
        if isinstance(saved.get("agent_histories"), dict):
            for name in AGENTS:
                if isinstance(saved["agent_histories"].get(name), list):
                    st.session_state.agent_histories[name] = saved["agent_histories"][name]
        for key in ("council_messages", "activity", "team_feed"):
            if isinstance(saved.get(key), list):
                st.session_state[key] = saved[key]
        if isinstance(saved.get("agent_live_status"), dict):
            for name in AGENTS:
                entry = saved["agent_live_status"].get(name)
                if isinstance(entry, dict):
                    if entry.get("state") == "working":
                        entry["state"] = "idle"
                        entry["task"] = "Standby"
                    st.session_state.agent_live_status[name] = entry
        for key in ("reports_generated", "rejected_tasks", "api_calls", "revisions"):
            if isinstance(saved.get(key), int):
                st.session_state[key] = saved[key]
        if saved.get("last_report"):
            st.session_state.last_report = saved["last_report"]
        if saved.get("pending_task") and saved.get("pending_plan"):
            st.session_state.pending_task = saved["pending_task"]
            st.session_state.pending_plan = saved["pending_plan"]
            st.session_state.task_status = "AWAITING APPROVAL"
        elif isinstance(saved.get("task_status"), str):
            st.session_state.task_status = (
                saved["task_status"]
                if saved["task_status"] in ("IDLE", "REPORT READY", "REJECTED")
                else "IDLE"
            )
    except Exception:
        pass


hydrate_session()

# ================= AI ENGINE =================


def _content_to_text(content):
    """Kuch models content string ki jagah list of parts bhejte hain."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                parts.append(item.get("text", "") or "")
        return "\n".join(p for p in parts if p)
    return "" if content is None else str(content)


def build_messages(system_prompt, user_prompt, history=None):
    msgs = [{"role": "system", "content": system_prompt}]
    if history:
        clean = [
            m for m in history
            if m.get("role") in ("user", "assistant") and m.get("content")
        ]
        msgs.extend(clean[-HISTORY_LIMIT:])
    msgs.append({"role": "user", "content": user_prompt})
    return msgs


def current_model():
    custom = (st.session_state.get("custom_model") or "").strip()
    return custom or st.session_state.get("model_choice", DEFAULT_MODEL)


def response_language_instruction():
    """Selected language controls both the AI reply and its spoken voice."""
    mode = st.session_state.get("response_language", "Pakistani Urdu")
    if mode == "English":
        return (
            "\n\nRESPONSE LANGUAGE: Reply naturally and clearly in English. "
            "Keep code, commands, file paths, and technical identifiers exact."
        )
    return (
        "\n\nRESPONSE LANGUAGE: Reply in natural Pakistani Urdu using Urdu script "
        "(اردو رسم الخط), not Roman Urdu. Keep standard cybersecurity and software "
        "terms, product names, commands, code, and file paths in English exactly "
        "where appropriate. Do not mix Hindi. Use short sentences and natural "
        "Pakistani phrasing so the Urdu neural voice can pronounce it clearly."
    )


def _ai_payload(system_prompt, user_prompt, history=None, stream=False):
    localized_system_prompt = system_prompt + response_language_instruction()
    payload = {
        "model": current_model(),
        "messages": build_messages(localized_system_prompt, user_prompt, history),
        "temperature": float(st.session_state.get("temperature", 0.4)),
        "max_tokens": int(st.session_state.get("max_tokens", 1800)),
    }
    if stream:
        payload["stream"] = True
    return payload


def ask_ai(system_prompt, user_prompt, history=None):
    """Non-streaming AI call — retry logic ke sath (429/timeout/5xx)."""
    if not API_KEY:
        raise RuntimeError(
            "OPENROUTER_API_KEY load nahi hui. Local PC par project folder ki "
            ".env file check karein. Streamlit Cloud par App → Settings → Secrets "
            "mein OPENROUTER_API_KEY set karein. API key chat mein share na karein."
        )

    st.session_state.api_calls += 1
    payload = _ai_payload(system_prompt, user_prompt, history)
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.post(
                API_URL, headers=HEADERS, json=payload, timeout=(15, 120)
            )
        except (requests.Timeout, requests.ConnectionError) as exc:
            last_error = f"Network issue ({exc.__class__.__name__})"
            time.sleep(2 * attempt)
            continue

        if response.status_code == 429:
            last_error = "Rate limit (HTTP 429) — app khud retry kar raha hai"
            time.sleep(5 * attempt)
            continue

        if response.status_code >= 500:
            last_error = f"AI server error (HTTP {response.status_code})"
            time.sleep(3 * attempt)
            continue

        if response.status_code == 404:
            raise RuntimeError(
                f"Model '{payload['model']}' nahi mila (404). "
                "Sidebar se doosra model chunein ya custom model ID sahi karein."
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError(
                f"AI service invalid response: HTTP {response.status_code}"
            ) from exc

        if not response.ok:
            err = data.get("error", {}).get(
                "message", f"HTTP {response.status_code}"
            )
            raise RuntimeError(str(err)[:500])

        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("AI ne koi response return nahi kiya.")

        answer = _content_to_text(choices[0].get("message", {}).get("content"))
        if not answer.strip():
            raise RuntimeError("AI ka response empty hai.")
        return answer.strip()

    raise RuntimeError(f"AI call {MAX_RETRIES} tries ke baad bhi fail: {last_error}")


def ask_ai_stream(system_prompt, user_prompt, history=None):
    """Streaming AI call — text chunks ka generator. Errors text mein yield hote hain."""
    if not API_KEY:
        def no_key():
            yield "⚠️ **OPENROUTER_API_KEY .env file mein nahi mili.**"
        return no_key()

    st.session_state.api_calls += 1
    payload = _ai_payload(system_prompt, user_prompt, history, stream=True)

    def generator():
        try:
            with requests.post(
                API_URL, headers=HEADERS, json=payload,
                timeout=(15, 180), stream=True,
            ) as response:
                if response.status_code != 200:
                    try:
                        data = response.json()
                        message = data.get("error", {}).get(
                            "message", f"HTTP {response.status_code}"
                        )
                    except Exception:
                        message = f"HTTP {response.status_code}"
                    yield f"\n\n⚠️ **API ERROR:** {message}"
                    return

                response.encoding = "utf-8"
                for line in response.iter_lines(decode_unicode=True):
                    if not line or not line.startswith("data:"):
                        continue
                    chunk = line[5:].strip()
                    if chunk == "[DONE]":
                        break
                    try:
                        event = json.loads(chunk)
                    except ValueError:
                        continue
                    if isinstance(event.get("error"), dict):
                        yield (
                            "\n\n⚠️ **STREAM ERROR:** "
                            f"{event['error'].get('message', 'unknown')}"
                        )
                        return
                    choices = event.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    piece = _content_to_text(delta.get("content"))
                    if piece:
                        yield piece
        except requests.RequestException as exc:
            yield f"\n\n⚠️ **Connection error:** {exc.__class__.__name__}"

    return generator()


def _prefixed(generator, prefix):
    yield prefix
    for chunk in generator:
        yield chunk


def is_error_text(text):
    return any(marker in text for marker in ERROR_MARKERS)

# ================= TEAM LIVE =================

STATE_LABELS = {
    "idle": "STANDBY",
    "working": "WORKING",
    "done": "DONE",
    "error": "ERROR",
}


def set_agent_state(name, state, task):
    """Agent ka live status update karta hai (board + cards isi se render hote hain)."""
    st.session_state.agent_live_status[name] = {
        "state": state,
        "task": task,
        "since": datetime.now().strftime("%H:%M:%S"),
    }


def team_board_html():
    tiles = []
    for name, info in AGENTS.items():
        live = st.session_state.agent_live_status.get(name) or {
            "state": "idle", "task": "Standby", "since": None,
        }
        state = live.get("state", "idle")
        task = html.escape(str(live.get("task") or "Standby")[:34])
        since = live.get("since")
        since_txt = f"since {since}" if since else ""
        avatar_uri = AGENT_AVATAR_DATA.get(name, "")
        tiles.append(f"""
<div class="ttile st-{state}">
  <div class="tt-top">
    <div class="tt-ava"><img src="{avatar_uri}" alt="{html.escape(name)} avatar"></div>
    <div class="tt-state">{STATE_LABELS.get(state, state.upper())}</div>
  </div>
  <div class="tt-name">{html.escape(name.upper())}</div>
  <div class="tt-role">{html.escape(info['role'])}</div>
  <div class="tt-task">{task}<br><span style="font-size:8.5px;color:#5d7a94;letter-spacing:.08em">{since_txt}</span></div>
</div>""")
    return '<div class="tboard">' + "".join(tiles) + "</div>"


def feed_post(agent, text, kind="status"):
    """War room feed mein naya message add karta hai (naye sab se upar)."""
    st.session_state.team_feed.insert(0, {
        "agent": agent,
        "text": text,
        "kind": kind,
        "time": datetime.now().strftime("%H:%M:%S"),
    })
    st.session_state.team_feed = st.session_state.team_feed[:60]


def handoff_post(from_name, to_name, note=""):
    """Agent-to-agent work transfer feed message."""
    text = f"{from_name} → {to_name} handoff complete"
    if note:
        text += f" — {note}"
    feed_post(to_name, text, "handoff")


def agent_summary(text, limit=150):
    """Agent ke review ki pehli meaningful line — feed message ke liye."""
    for line in text.splitlines():
        clean = line.strip().lstrip("#*-—> ").strip()
        if clean:
            return (clean[:limit] + "…") if len(clean) > limit else clean
    return "Review complete — details report mein."


def parse_sync(text):
    """SYNC/BRIEF output ko (agent_name, line) pairs mein parse karta hai."""
    found = []
    for line in text.splitlines():
        match = re.match(
            r"^\s*(SEMI|LEVA|HEEN|ALIYA)\s*[:\-–]\s*(.+)$",
            line.strip(), re.IGNORECASE,
        )
        if match:
            name = match.group(1).title()
            if name in AGENTS:
                found.append((name, match.group(2).strip()[:220]))
    if not found:
        found = [("Aliya", agent_summary(text, 200))]
    return found


def feed_bubble_html(entry):
    info = AGENTS.get(entry.get("agent"), {
        "icon": "📡", "role": "SYSTEM", "color": "#8ba7c0",
    })
    kind = entry.get("kind", "status")
    text = html.escape(entry.get("text", ""))
    return f"""
<div class="tmsg tmsg-{kind}" style="--ac:{info['color']}">
  <div class="tmsg-ava">{info['icon']}</div>
  <div class="tmsg-body">
    <div class="tmsg-head"><b>{html.escape(str(entry.get('agent', '')).upper())}</b><span>{html.escape(info['role'])}</span><time>{entry.get('time', '')}</time></div>
    <div class="tmsg-text">{text}</div>
  </div>
</div>"""


def render_feed(entries, limit=25):
    if not entries:
        return (
            '<div class="small-muted">War room feed khaali hai — '
            "Council mission start karein ya TEAM BRIEFING chalayein.</div>"
        )
    bubbles = "".join(feed_bubble_html(e) for e in entries[:limit])
    return f'<div class="feedwrap">{bubbles}</div>'


def live_head(label):
    return f'<div class="livehead"><span class="livedot"></span>{label}</div>'


def update_live(board_ph, feed_ph, label="TEAM LIVE — MISSION IN PROGRESS"):
    """Live mission panel (board + feed) ko refresh karta hai run ke doran."""
    board_ph.markdown(
        live_head(label) + team_board_html(), unsafe_allow_html=True,
    )
    feed_ph.markdown(
        render_feed(st.session_state.team_feed[:8]), unsafe_allow_html=True,
    )

# ================= VOICE ENGINE =================

STT_LANGUAGE_OPTIONS = {
    "Urdu — Pakistan": "ur-PK",
    "English — US": "en-US",
}
AGENT_VOICE_PROFILES = {
    "Semi": {
        "Pakistani Urdu": {"voice": "ur-PK-UzmaNeural", "label": "Uzma • Pakistani Urdu female", "fallback_lang": "ur", "rate": "-7%", "pitch": "+0Hz"},
        "English": {"voice": "en-US-JennyNeural", "label": "Jenny • English female", "fallback_lang": "en", "rate": "-5%", "pitch": "+0Hz"},
    },
    "Leva": {
        "Pakistani Urdu": {"voice": "ur-IN-GulNeural", "label": "Gul • Urdu female (India locale), lower register", "fallback_lang": "ur", "rate": "-3%", "pitch": "-4Hz"},
        "English": {"voice": "en-US-AriaNeural", "label": "Aria • English female", "fallback_lang": "en", "rate": "-3%", "pitch": "-1Hz"},
    },
    "Heen": {
        "Pakistani Urdu": {"voice": "ur-PK-UzmaNeural", "label": "Uzma • Pakistani Urdu female, brighter profile", "fallback_lang": "ur", "rate": "-4%", "pitch": "+5Hz"},
        "English": {"voice": "en-US-EmmaNeural", "label": "Emma • English female", "fallback_lang": "en", "rate": "-7%", "pitch": "+2Hz"},
    },
    "Aliya": {
        "Pakistani Urdu": {"voice": "ur-IN-GulNeural", "label": "Gul • Urdu female (India locale), warmer profile", "fallback_lang": "ur", "rate": "-1%", "pitch": "+2Hz"},
        "English": {"voice": "en-US-AvaNeural", "label": "Ava • English female", "fallback_lang": "en", "rate": "-4%", "pitch": "-2Hz"},
    },
}
DEFAULT_VOICE_PROFILE = {
    "Pakistani Urdu": {"voice": "ur-PK-UzmaNeural", "label": "Uzma • Pakistani Urdu female", "fallback_lang": "ur", "rate": "-6%", "pitch": "+0Hz"},
    "English": {"voice": "en-US-AriaNeural", "label": "Aria • English female", "fallback_lang": "en", "rate": "-6%", "pitch": "+0Hz"},
}


def get_agent_voice_profile(agent_name=None, mode=None):
    selected_mode = mode or st.session_state.get("response_language", "Pakistani Urdu")
    if selected_mode not in ("Pakistani Urdu", "English"):
        selected_mode = "Pakistani Urdu"
    profiles = AGENT_VOICE_PROFILES.get(agent_name, DEFAULT_VOICE_PROFILE)
    return profiles.get(selected_mode, DEFAULT_VOICE_PROFILE[selected_mode])
VOICE_MAX_CHARS = 4500


def transcribe_audio(audio_bytes, lang="ur-PK"):
    """Recorded clip ko selected language mein text mein convert karta hai."""
    if sr_lib is None:
        return None, "SpeechRecognition library nahi hai — `pip install SpeechRecognition`"
    try:
        recognizer = sr_lib.Recognizer()
        with sr_lib.AudioFile(io.BytesIO(audio_bytes)) as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.3)
            audio_data = recognizer.record(source)
        text = recognizer.recognize_google(audio_data, language=lang)
        return text.strip(), None
    except sr_lib.UnknownValueError:
        return None, "Awaaz clear nahi thi — mic ke qareeb aa kar dobara boliye."
    except sr_lib.RequestError:
        return None, "Speech recognition service tak connection fail — internet check karein."
    except Exception as exc:
        return None, (
            f"Audio process error ({exc.__class__.__name__}) — "
            "Chrome/Edge browser try karein."
        )


def clean_text_for_tts(text):
    """Markdown ko saaf karta hai, magar Urdu/English punctuation ko preserve rakhta hai."""
    out_lines = []
    in_code = False
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code or line in ("---", "***"):
            continue
        line = re.sub(r"`([^`]*)`", r"\1", line)
        line = re.sub(r"\*\*([^*]+)\*\*", r"\1", line)
        line = re.sub(r"(?<!\*)\*([^*]+)\*", r"\1", line)
        line = re.sub(r"^\s{0,3}#{1,6}\s*", "", line)
        line = re.sub(r"^\s*[-*+]\s+", "", line)
        line = re.sub(r"^\s*\d+[.)]\s+", "", line)
        line = re.sub(r"\[(.*?)\]\((.*?)\)", r"\1", line)
        if line:
            out_lines.append(line)
    return "۔ ".join(out_lines)[:VOICE_MAX_CHARS].strip()


def _edge_tts_audio_bytes(text, voice, rate="-6%", pitch="+0Hz"):
    """Microsoft Edge neural TTS ko MP3 bytes mein synthesize karta hai."""
    async def collect_audio():
        communicate = edge_tts.Communicate(
            text=text,
            voice=voice,
            rate=rate,
            volume="+0%",
            pitch=pitch,
        )
        audio = bytearray()
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio":
                audio.extend(chunk.get("data", b""))
        if not audio:
            raise RuntimeError("Neural TTS ne audio return nahi ki.")
        return bytes(audio)

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(collect_audio())

    # Safe fallback for environments where an event loop is already running.
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, collect_audio()).result(timeout=90)


def _speech_language_for_text(text):
    """Script detection protects saved Urdu messages if the user later switches to English."""
    has_urdu_script = any("\u0600" <= char <= "\u06ff" for char in text)
    if has_urdu_script:
        return "Pakistani Urdu"
    return st.session_state.get("response_language", "Pakistani Urdu")


def tts_audio_bytes(text, lang=None, agent_name=None):
    """Har agent ke assigned neural speaker se audio banata hai."""
    if not text:
        raise RuntimeError("TTS ke liye text khaali hai")
    mode = _speech_language_for_text(text)
    profile = get_agent_voice_profile(agent_name, mode)

    if edge_tts is not None:
        return _edge_tts_audio_bytes(
            text,
            profile["voice"],
            rate=profile.get("rate", "-6%"),
            pitch=profile.get("pitch", "+0Hz"),
        )

    # gTTS is a fallback only. It cannot preserve separate agent identities.
    if gTTS is not None:
        mp3_fp = io.BytesIO()
        gTTS(text=text, lang=profile["fallback_lang"], slow=False).write_to_fp(mp3_fp)
        return mp3_fp.getvalue()

    raise RuntimeError("TTS engine missing — `pip install edge-tts gTTS` chalayein.")


def render_voice_out(text, autoplay=True, agent_name=None):
    """Selected agent ki apni voice mein jawab sunata hai."""
    if edge_tts is None and gTTS is None:
        st.warning(
            "🔊 **Voice output unavailable** — terminal mein "
            "`pip install edge-tts gTTS` run karein, phir app restart karein."
        )
        return
    clean = clean_text_for_tts(text)
    if not clean:
        return
    try:
        mode = _speech_language_for_text(clean)
        profile = get_agent_voice_profile(agent_name, mode)
        voice_label = profile["label"] if edge_tts is not None else f"Google TTS fallback • {mode}"
        with st.spinner(f"🔊 {agent_name or 'Council'} • {voice_label} voice tayyar ho rahi hai..."):
            data = tts_audio_bytes(clean, agent_name=agent_name)
        try:
            st.audio(data, format="audio/mp3", autoplay=autoplay)
        except TypeError:
            st.audio(data, format="audio/mp3")
        st.caption(
            f"🔊 Speaker: {agent_name or 'Council'} • {voice_label}. "
            "Agar auto-play na ho to ▶ PLAY dabayein."
        )
    except Exception as exc:
        st.warning(
            f"🔊 Voice output fail ({exc.__class__.__name__}): {str(exc)[:240]}. "
            "Internet connection check karein."
        )


def voice_capture(ui_key, label="🎤 Record kar ke baat karein"):
    """Mic se clip record kar ke text return karta hai (ya None)."""
    if not st.session_state.get("voice_mode", True):
        return None
    if not hasattr(st, "audio_input"):
        st.warning(
            "Voice input ke liye Streamlit >= 1.40 chahiye — "
            "`pip install -U streamlit`"
        )
        return None
    clip = st.audio_input(label, key=ui_key)
    if clip is None:
        return None
    with st.spinner("🎙 Aapki awaaz samajh raha hoon..."):
        text, err = transcribe_audio(
            clip.getvalue(), st.session_state.get("stt_lang", "ur-PK"),
        )
    if err:
        st.warning(f"🎤 {err}")
        return None
    if text:
        st.success(f'🗣 **Aap ne kaha:** "{text}"')
        return text
    return None

# ================= HELPERS =================


def log_activity(message):
    stamp = datetime.now().strftime("%H:%M:%S")
    st.session_state.activity.insert(0, f"{stamp}  |  {message}")
    st.session_state.activity = st.session_state.activity[:30]


def reset_conversations():
    for name in AGENTS:
        st.session_state.agent_histories[name] = []
    st.session_state.council_messages = []
    st.session_state.pending_task = None
    st.session_state.pending_plan = None
    st.session_state.revisions = 0
    st.session_state.task_status = "IDLE"
    st.session_state.last_report = ""
    st.session_state.team_feed = []
    for name in AGENTS:
        set_agent_state(name, "idle", "Standby")
    st.session_state.pop("feedback_input", None)
    log_activity("Conversation history cleared")
    save_session()


def agent_chat_md(agent_name):
    lines = [
        f"# {AGENTS[agent_name]['icon']} {agent_name} | "
        f"{AGENTS[agent_name]['role']} — Chat Export",
        f"_Exported: {datetime.now().strftime('%d %b %Y %H:%M')}_",
        "",
    ]
    for m in st.session_state.agent_histories[agent_name]:
        who = "**Commander**" if m["role"] == "user" else f"**{agent_name}**"
        lines.extend([who, "", m["content"], "", "---", ""])
    return "\n".join(lines)


def council_chat_md():
    lines = [
        "# 👑 Commander AI Council — Council Chat Export",
        f"_Exported: {datetime.now().strftime('%d %b %Y %H:%M')}_",
        "",
    ]
    for m in st.session_state.council_messages:
        who = "**Commander**" if m["role"] == "user" else "**Council**"
        lines.extend([who, "", m["content"], "", "---", ""])
    return "\n".join(lines)

# ================= SIDEBAR =================

with st.sidebar:
    st.markdown("""
<div class="sbrand">
  <div class="sbrand-badge">👑</div>
  <div>
    <div class="sbrand-title">CYBER OPS</div>
    <div class="sbrand-sub">COMMANDER • AI COUNCIL</div>
  </div>
</div>
""", unsafe_allow_html=True)
    st.caption("PERSONAL AI CYBER COMMAND CENTER")
    st.divider()

    st.markdown('<div class="slab">CONNECTION</div>', unsafe_allow_html=True)
    if API_KEY:
        st.success("OpenRouter key loaded")
    else:
        st.error("API key missing in .env")

    if "custom_model" not in st.session_state:
        st.session_state.custom_model = (
            "" if DEFAULT_MODEL in MODEL_OPTIONS else DEFAULT_MODEL
        )
    selected_default_index = (
        MODEL_OPTIONS.index(DEFAULT_MODEL) if DEFAULT_MODEL in MODEL_OPTIONS else 0
    )
    st.session_state.model_choice = st.selectbox(
        "OpenRouter model", MODEL_OPTIONS, index=selected_default_index,
        help="Free models par rate limits hoti hain — app khud retry karta hai.",
    )
    st.text_input(
        "CUSTOM MODEL ID (optional)",
        key="custom_model",
        placeholder="vendor/model:free",
        help="Agar OPENROUTER_MODEL environment/secrets mein custom ID set hai, "
             "woh yahan prefill ho jayegi.",
    )
    st.code(current_model(), language="text")
    st.caption(
        "Chaaron agents same model use karte hain, lekin har ek ka apna "
        "specialist role prompt aur apni history hai. Model ID current honi "
        "chahiye aur OpenRouter account par available honi chahiye."
    )

    if st.button("🧪 TEST OPENROUTER CONNECTION", use_container_width=True):
        if not API_KEY:
            st.error(
                "API key load nahi hui. Local `.env` ya Streamlit Cloud "
                "Settings → Secrets check karein."
            )
        else:
            try:
                with st.spinner("OpenRouter se test response aa raha hai..."):
                    test_answer = ask_ai(
                        "You are a connection test. Reply with exactly: CONNECTION OK.",
                        "Connection test. Reply with exactly: CONNECTION OK."
                    )
                st.success("OpenRouter connection successful.")
                st.caption(f"Model: {current_model()}")
                st.code(test_answer[:300])
            except Exception as api_exc:
                st.error("OpenRouter connection test failed.")
                st.code(str(api_exc)[:1200])

    st.divider()

    st.markdown('<div class="slab">COUNCIL SETTINGS</div>', unsafe_allow_html=True)
    st.session_state.temperature = st.slider(
        "TEMPERATURE", 0.0, 1.0, 0.4, 0.05,
        help="Kam = focused, zyada = creative",
    )
    st.session_state.max_tokens = st.slider(
        "MAX TOKENS", 400, 4000, 1800, 100,
        help="AI ke jawab ki maximum lambai",
    )
    st.session_state.team_sync = st.checkbox(
        "LIVE TEAM SYNC (cross-talk)", value=True,
        help="Review ke baad Semi, Leva, Heen ek doosre ke findings par "
             "1-line reaction dete hain (1 extra API call).",
    )

    st.divider()

    st.markdown('<div class="slab">VOICE CONTROL</div>', unsafe_allow_html=True)
    st.session_state.voice_mode = st.checkbox(
        "🎙 VOICE INPUT (bol kar baat)", value=True,
        help="Mic se record kar ke agents se baat karein. Pehli baar browser mic permission maange ga.",
    )
    st.session_state.auto_speak = st.checkbox(
        "🔊 AUTO SPEAK (jawab voice mein)", value=True,
        help="Har AI reply selected language ki voice mein suna jayega.",
    )
    response_mode = st.selectbox(
        "🗣 REPLY LANGUAGE / VOICE",
        ["Pakistani Urdu", "English"],
        index=0,
        key="response_language",
        help="Language switch Urdu/English dono AI reply aur mic input badalta hai. Har agent ka apna voice profile hai.",
    )
    st.session_state.stt_lang = "en-US" if response_mode == "English" else "ur-PK"
    voice_test_agent = st.selectbox(
        "VOICE PREVIEW MEMBER",
        list(AGENTS.keys()),
        key="voice_test_agent",
        help="Har agent ki apni Urdu aur English speaker profile hai.",
    )
    speaker_profile = get_agent_voice_profile(voice_test_agent, response_mode)
    speaker_caption = speaker_profile["label"] if edge_tts is not None else f"Google TTS fallback • {response_mode}"
    st.caption(
        f"🎙 Mic: {'English' if response_mode == 'English' else 'Urdu (Pakistan)'} "
        f"• 🔊 {voice_test_agent}: {speaker_caption}"
    )
    if sr_lib is None or (edge_tts is None and gTTS is None):
        missing = []
        if sr_lib is None:
            missing.append("SpeechRecognition")
        if edge_tts is None and gTTS is None:
            missing.append("edge-tts or gtts")
        st.warning(
            "VOICE BAND: ye packages install nahi hain — `pip install "
            + " ".join(missing)
            + "` run karein, phir app restart karein."
        )
    else:
        engine_name = "Edge Neural TTS" if edge_tts is not None else "Google TTS fallback"
        st.caption(f"🎙 Mic ready • 🔊 {engine_name} ready")
        if st.button("🔊 VOICE TEST karein", use_container_width=True):
            sample = (
                "السلام علیکم کمانڈر۔ آپ کا وائس سسٹم تیار ہے۔"
                if response_mode != "English"
                else "Hello Commander. Your English voice system is ready."
            )
            render_voice_out(sample, autoplay=True, agent_name=voice_test_agent)
        with st.expander("🩺 VOICE DOCTOR — masla pakdein"):
            st.caption("Ek click mein poora voice system check hoga.")
            if st.button("DOCTOR CHALAO", use_container_width=True):
                st.session_state["doctor_run"] = True
            if st.session_state.get("doctor_run"):
                ver = getattr(st, "__version__", "unknown")
                st.markdown(f"- **Streamlit version:** `{ver}`")
                if hasattr(st, "audio_input"):
                    st.markdown("- **Mic input (audio_input):** READY")
                else:
                    st.markdown(
                        "- **Mic input (audio_input):** NAHI HAI — "
                        "`pip install -U streamlit` karein (1.40+ chahiye)"
                    )
                if edge_tts is not None:
                    st.markdown("- **Edge Neural TTS:** READY — each agent has an assigned Urdu/English speaker")
                elif gTTS is not None:
                    st.markdown("- **Edge Neural TTS:** not installed; Google TTS fallback READY")
                else:
                    st.markdown("- **TTS speaker:** NOT READY — `pip install edge-tts gTTS` karein")
                if sr_lib is None:
                    st.markdown(
                        "- **SpeechRecognition (mic samajhne ke liye):** NAHI HAI — "
                        "`pip install SpeechRecognition` karein"
                    )
                else:
                    st.markdown("- **SpeechRecognition (mic):** READY")
                if edge_tts is not None or gTTS is not None:
                    try:
                        _sample = (
                            "السلام علیکم۔ یہ اردو آواز کا ٹیسٹ ہے۔"
                            if response_mode != "English"
                            else "This is an English voice test."
                        )
                        _b = tts_audio_bytes(_sample)
                        st.markdown(
                            f"- **Selected TTS service:** READY (test clip {len(_b)} bytes)"
                        )
                    except Exception as _e:
                        st.markdown(
                            f"- **Selected TTS service:** FAIL — "
                            f"`{_e.__class__.__name__}` — internet/proxy check karein"
                        )
                st.caption(
                    "Har agent ki apni speaker profile hai. Urdu mein do available female Urdu voices ko different pitch/rate profiles ke saath assign kiya gaya hai; English mein chaar distinct female neural voices hain. Browser auto-play block kare to ▶ PLAY dabayein."
                )

    st.divider()

    st.markdown('<div class="slab">AUTHORITY</div>', unsafe_allow_html=True)
    st.info("Permission mode: task approval")
    st.caption(
        "Approval of a plan does not authorize destructive or external actions."
    )

    st.divider()

    st.markdown('<div class="slab">DATA CONTROL</div>', unsafe_allow_html=True)
    if st.button("🧹 Clear all conversations", use_container_width=True):
        reset_conversations()
        st.rerun()

    if st.button("🧮 Reset stats", use_container_width=True):
        st.session_state.reports_generated = 0
        st.session_state.rejected_tasks = 0
        st.session_state.api_calls = 0
        st.session_state.activity = []
        save_session()
        st.rerun()

    st.download_button(
        "⬇️ Export council chat (.md)",
        data=council_chat_md(),
        file_name=f"commander_council_chat_{datetime.now():%Y%m%d_%H%M}.md",
        mime="text/markdown",
        use_container_width=True,
    )

    st.caption(f"COMMANDER AI COUNCIL • {APP_VERSION}")

# ================= HEADER =================

voice_pill = (
    f'<span class="spill sp-cyan"><i></i>🎙 {st.session_state.get("response_language", "Pakistani Urdu").upper()} VOICE</span>'
    if st.session_state.get("voice_mode", True)
    else '<span class="spill sp-gray"><i></i>🎙 VOICE OFF</span>'
)

head_l, head_r = st.columns([3.9, 1])
with head_l:
    st.markdown(f"""
<div class="topbar">
  <div class="brand">
    <div class="brand-badge">👑</div>
    <div>
      <div class="brand-title">COMMANDER <b>AI COUNCIL</b></div>
      <div class="brand-sub">NEURAL COMMAND INTERFACE • CYBER OPERATIONS</div>
      <div class="pillrow">
        {status_pill(st.session_state.task_status)}
        {voice_pill}
        <span class="spill sp-green"><i></i>TEAM 4/4 ONLINE</span>
        <span class="spill sp-gray"><i></i>{current_model()[:22]}</span>
        <span class="spill sp-cyan"><i></i>{APP_VERSION} CYBER BUILD</span>
      </div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)
with head_r:
    components.html(CLOCK_HTML, height=122, scrolling=False)

# ---- LIVE SYSTEM TICKER (command-center marquee) ----
ticker_items = [
    f"AI ENGINE {'ONLINE' if API_KEY else 'OFFLINE'}",
    "COUNCIL ROSTER 4/4 ACTIVE",
    f"MISSION STATUS :: {st.session_state.task_status}",
    f"MODEL :: {current_model()[:28]}",
    f"VOICE LINK :: {'ARMED' if st.session_state.get('voice_mode', True) else 'MUTED'}",
    f"REPORTS DELIVERED :: {st.session_state.reports_generated}",
    f"BUILD {APP_VERSION} CYBER COMMAND DOME",
]
_tk = "".join(f'<span class="tk-item"><i></i>{t}</span>' for t in ticker_items)
st.markdown(
    f'<div class="ticker"><div class="ticker-track">{_tk}{_tk}</div></div>',
    unsafe_allow_html=True,
)

# ---- IMMERSIVE CYBER COMMAND ROOM ----
_agent_configured = len(AGENTS)
_room_voice = "EDGE NEURAL TTS READY" if edge_tts is not None else ("GOOGLE TTS FALLBACK" if gTTS is not None else "VOICE ENGINE MISSING")
_room_key = "API KEY CONFIGURED" if API_KEY else "API KEY MISSING"
st.markdown(f"""
<div class="room-scene" style="--room-bg:url('{ROOM_BACKGROUND_DATA_URI}')">
  <div class="room-head">
    <div class="room-kicker">COMMANDER CYBER INTELLIGENCE // OPERATIONS DOME</div>
    <div class="room-live"><i></i> NEURAL COMMAND ROOM</div>
  </div>
  <div class="room-core"><div class="room-core-label"><span>◈</span>AI CORE<br>4 SPECIALISTS</div></div>
  <div class="room-hud-row">
    <div class="room-hud"><small>MODEL UPLINK</small><b>{html.escape(current_model()[:24])}</b></div>
    <div class="room-hud"><small>MISSION STATE</small><b>{html.escape(st.session_state.task_status)}</b></div>
    <div class="room-hud"><small>COUNCIL / API CALLS</small><b>{_agent_configured} MEMBERS / {st.session_state.api_calls} CALLS</b></div>
    <div class="room-hud"><small>VOICE ENGINE</small><b>{html.escape(_room_voice)}</b></div>
  </div>
</div>
""", unsafe_allow_html=True)

# ---- VOICE SYSTEM ALERT (agar voice packages missing hon to upar bara banner) ----
_voice_missing = []
if edge_tts is None and gTTS is None:
    _voice_missing.append("edge-tts or gtts")
if sr_lib is None:
    _voice_missing.append("SpeechRecognition")
if _voice_missing:
    st.error(
        "🔊 **VOICE SYSTEM BAND HAI** — ye packages install nahi hain: `"
        + " ".join(_voice_missing)
        + "`  \n**Hal (PC par):** project folder mein CMD kholein → "
        "`venv\\Scripts\\activate` → `pip install " + " ".join(_voice_missing)
        + "` → app restart (Ctrl+C, phir `streamlit run app.py`). "
        "**YA asaan tareeqa:** `install_voice_fix.bat` ko project folder mein "
        "copy kar ke double-click karein — sab khud install ho jayega."
    )
elif not hasattr(st, "audio_input"):
    st.warning(
        "🎙 Mic input ke liye Streamlit >= 1.40 chahiye — terminal mein "
        "`pip install -U streamlit` chalayen aur app restart karein."
    )

st.markdown("")

# ================= KPI DASHBOARD =================

status_tone = STATUS_TONES.get(st.session_state.task_status, "gray")

k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    st.markdown(kpi_card(
        "AI ENGINE", "READY" if API_KEY else "OFFLINE",
        "openrouter uplink", "📡", "cyan" if API_KEY else "red",
    ), unsafe_allow_html=True)
with k2:
    st.markdown(kpi_card(
        "TASK STATUS", st.session_state.task_status,
        "mission pipeline", "🎯", status_tone,
    ), unsafe_allow_html=True)
with k3:
    st.markdown(kpi_card(
        "REPORTS", str(st.session_state.reports_generated),
        "approved tasks delivered", "📊", "green",
    ), unsafe_allow_html=True)
with k4:
    st.markdown(kpi_card(
        "REJECTED", str(st.session_state.rejected_tasks),
        "declined by commander", "🚫", "red",
    ), unsafe_allow_html=True)
with k5:
    st.markdown(kpi_card(
        "API CALLS", str(st.session_state.api_calls),
        f"session total • retry x{MAX_RETRIES}", "☎️", "violet",
    ), unsafe_allow_html=True)

st.markdown("")

st.markdown(build_pipeline(st.session_state.task_status), unsafe_allow_html=True)

st.divider()

# ================= COUNCIL MEMBERS =================

st.markdown(section_title(
    "COUNCIL MEMBERS", "live team board • specialist roles • shared model",
), unsafe_allow_html=True)

CARD_CHIP_MAP = {
    "idle": ("alive-idle", "STANDBY"),
    "working": ("alive-working", "WORKING"),
    "done": ("alive-done", "DONE"),
    "error": ("alive-error", "ERROR"),
}

cols = st.columns(4, gap="medium")
for col, (name, info) in zip(cols, AGENTS.items()):
    live = st.session_state.agent_live_status.get(name) or {}
    lstate = live.get("state", "idle")
    ltask = html.escape(str(live.get("task") or "Standby")[:52])
    avatar_uri = AGENT_AVATAR_DATA.get(name, "")
    voice_mode_now = st.session_state.get("response_language", "Pakistani Urdu")
    voice_profile = get_agent_voice_profile(name, voice_mode_now)
    with col:
        st.markdown(f"""
<div class="agent-pod {name.lower()}">
  <div class="agent-avatar-frame"><img src="{avatar_uri}" alt="{html.escape(name)} AI avatar"></div>
  <div class="agent-pod-name">{html.escape(name.upper())}</div>
  <div class="agent-pod-role">{html.escape(info['role'])}</div>
  <div class="agent-pod-status {html.escape(lstate)}"><i></i>{html.escape(lstate.upper())}</div>
  <div class="agent-pod-voice">VOICE / {html.escape(voice_profile['label'])}</div>
  <div class="agent-pod-task">▸ {ltask}</div>
</div>
""", unsafe_allow_html=True)

st.caption(
    "Har member ki apni conversation history aur specialist instructions hain. "
    "Model/provider shared hai — TEAM FLOOR tab mein live board aur war room feed dekhein."
)

# ================= WORKSPACE =================

st.divider()
tabs = st.tabs([
    "💬 AGENT CHANNELS",
    "👑 COUNCIL COMMAND",
    "🛰 TEAM FLOOR",
    "📡 SYSTEM MONITOR",
    "🗂 ACTIVITY LOG",
])

# -------------------- TAB 1: AGENT CHANNELS --------------------

with tabs[0]:
    st.markdown(section_title("AGENT CHANNELS", "har specialist se direct line"), unsafe_allow_html=True)

    selected_agent = st.selectbox(
        "Select your AI team member",
        list(AGENTS.keys()),
        format_func=lambda n: f"{AGENTS[n]['icon']}  {n}  |  {AGENTS[n]['role']}",
    )
    info = AGENTS[selected_agent]

    selected_avatar = AGENT_AVATAR_DATA.get(selected_agent, "")
    selected_voice_profile = get_agent_voice_profile(selected_agent, st.session_state.get("response_language", "Pakistani Urdu"))
    st.markdown(
        f"""<div class="agent-chat-profile">
        <img src="{selected_avatar}" alt="{html.escape(selected_agent)} avatar">
        <div><div class="profile-name">{html.escape(selected_agent.upper())}</div>
        <div class="profile-role">{html.escape(info['role'])}</div>
        <div class="profile-voice">◉ {html.escape(selected_voice_profile['label'])}</div></div></div>""",
        unsafe_allow_html=True,
    )

    for msg in st.session_state.agent_histories[selected_agent]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # ---- Auto-speak: pichle run se queued voice play (sirf ek dafa) ----
    speak_request = st.session_state.pop("speak_now", None)
    if (
        speak_request == selected_agent
        and st.session_state.agent_histories[selected_agent]
    ):
        last_msg = st.session_state.agent_histories[selected_agent][-1]
        if last_msg["role"] == "assistant" and not is_error_text(last_msg["content"]):
            render_voice_out(last_msg["content"], agent_name=selected_agent)

    voice_text = voice_capture(
        f"voice_in_{selected_agent}",
        f"🎤 {selected_agent} se bol kar baat karein",
    )

    agent_prompt = st.chat_input(
        f"Commander, {selected_agent} se baat karein...",
        key=f"chat_{selected_agent}",
    )

    effective_prompt = voice_text or agent_prompt
    if effective_prompt:
        history = st.session_state.agent_histories[selected_agent]
        history.append({"role": "user", "content": effective_prompt})
        if voice_text:
            st.session_state.pop(f"voice_in_{selected_agent}", None)
            log_activity(f"Voice input used in {selected_agent} channel")
        set_agent_state(selected_agent, "working", "Direct channel par reply")
        try:
            with st.chat_message("assistant"):
                with st.spinner(f"{selected_agent} soch raha hai..."):
                    answer = ask_ai(info["prompt"], effective_prompt, history[:-1])
                st.markdown(answer)
            if is_error_text(answer):
                log_activity(f"{selected_agent} error in individual channel")
                set_agent_state(selected_agent, "error", "Channel reply failed")
            else:
                log_activity(f"{selected_agent} replied in individual channel")
                set_agent_state(selected_agent, "done", "Channel reply complete")
            history.append({"role": "assistant", "content": answer})
        except Exception as exc:
            error_message = f"⚠️ **AI ERROR:** {exc}"
            with st.chat_message("assistant"):
                st.error(f"{selected_agent} ka response nahi aa saka.")
                st.markdown(str(exc))
            history.append({
                "role": "assistant",
                "content": error_message,
            })
            set_agent_state(selected_agent, "error", "Channel reply failed")
            log_activity(f"{selected_agent} API error in individual channel")
        save_session()
        if not is_error_text(history[-1]["content"]) and st.session_state.get("auto_speak", True):
            st.session_state["speak_now"] = selected_agent
        st.rerun()

    if st.session_state.agent_histories[selected_agent]:
        last_msg = st.session_state.agent_histories[selected_agent][-1]
        if last_msg["role"] == "assistant" and not is_error_text(last_msg["content"]):
            if st.button("🔊 Aakhri jawab sunayein", use_container_width=True):
                render_voice_out(last_msg["content"], agent_name=selected_agent)
        st.download_button(
            f"⬇️ Export {selected_agent} chat (.md)",
            data=agent_chat_md(selected_agent),
            file_name=f"agent_{selected_agent.lower()}_{datetime.now():%Y%m%d_%H%M}.md",
            mime="text/markdown",
        )

# -------------------- TAB 2: COUNCIL COMMAND --------------------

with tabs[1]:
    st.markdown(section_title("TASK AUTHORIZATION", "plan → approval → team review → report"), unsafe_allow_html=True)
    st.write(
        "Task likhein. Aliya pehle plan banayegi. Aapki approval ke baad "
        "poori team live kaam karti hui nazar aayegi — board, handoffs, sync."
    )

    for msg in st.session_state.council_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # ---- New task input (voice + typed) ----
    if st.session_state.pending_task is None:
        voice_task = voice_capture("voice_in_council", "🎤 Task bol kar batayein")
        task_prompt = st.chat_input(
            "Commander, apna task yahan likhein...", key="council_task"
        )
        task_final = voice_task or task_prompt
        if task_final:
            if voice_task:
                st.session_state.pop("voice_in_council", None)
                log_activity("Voice task input used in Council")
            st.session_state.council_messages.append({
                "role": "user", "content": task_final,
            })
            st.session_state.task_status = "PLANNING"
            for nm in ("Semi", "Leva", "Heen"):
                set_agent_state(nm, "idle", "Standby — review round await")
            set_agent_state("Aliya", "working", "Execution plan draft ho raha hai")
            feed_post("Aliya", "Naya task receive hua — execution plan draft kar rahi hoon.", "status")
            try:
                with st.status(
                    "👑 Aliya approval plan bana rahi hai...", expanded=True
                ) as status:
                    started = time.time()
                    plan = ask_ai(PLAN_PROMPT, task_final)
                    st.markdown(plan)
                    status.update(
                        label=(
                            "✅ Aliya ka plan tayyar "
                            f"({time.time() - started:.1f}s)"
                        ),
                        state="complete",
                        expanded=False,
                    )
                set_agent_state("Aliya", "done", "Plan ready — approval awaited")
                feed_post("Aliya", "Execution plan ready — Commander ki approval ka intezar.", "report")
                st.session_state.pending_task = task_final
                st.session_state.pending_plan = plan
                st.session_state.revisions = 0
                st.session_state.task_status = "AWAITING APPROVAL"
                log_activity("New task plan prepared; waiting for Commander approval")
            except Exception as exc:
                st.session_state.task_status = "PLAN FAILED"
                set_agent_state("Aliya", "error", "Planning failed")
                feed_post("Aliya", f"Planning fail hui ({exc.__class__.__name__}) — Commander, naya task dein.", "alert")
                st.session_state.council_messages.append({
                    "role": "assistant",
                    "content": f"⚠️ **Planning error:** {exc}",
                })
                log_activity("Planning failed")
            save_session()
            st.rerun()

    # ---- Approval area ----
    if st.session_state.pending_task:
        st.markdown(
            '<div class="panel">⏳ <b>WAITING FOR COMMANDER APPROVAL</b></div>',
            unsafe_allow_html=True,
        )
        st.markdown("**Requested task**")
        st.info(st.session_state.pending_task)

        revision_note = (
            f" _(Revision {st.session_state.revisions})_"
            if st.session_state.revisions else ""
        )
        st.markdown(f"**Council plan**{revision_note}")
        st.markdown(st.session_state.pending_plan)

        with st.expander("✏️ PLAN EDIT (optional)"):
            st.text_area(
                "Plan ka final version edit karein:",
                value=st.session_state.pending_plan,
                key=f"plan_editor_{st.session_state.revisions}",
                height=280,
            )
            st.caption(
                "Approve karte waqt yehi edited plan Council ko diya jayega "
                "(agar aap ne change kiya ho)."
            )

        st.warning(
            "Plan ko check karein. Approval sirf AI report banane ke liye hai. "
            "Real system, network, account, destructive ya external action ke "
            "liye separate explicit approval zaroori hai."
        )

        st.markdown("**🧭 COMMANDER DECISION**")
        feedback = st.text_input(
            "Request changes? Aliya ko feedback likhein:",
            key="feedback_input",
            placeholder="e.g. Step 2 ko zyada technical banayein...",
        )

        approve_col, changes_col, reject_col = st.columns(3)
        approve_clicked = False
        changes_clicked = False
        reject_clicked = False
        with approve_col:
            approve_clicked = st.button(
                "✅ APPROVE PLAN & GENERATE REPORT",
                type="primary",
                use_container_width=True,
            )
        with changes_col:
            changes_clicked = st.button("✏️ REQUEST CHANGES", use_container_width=True)
        with reject_col:
            reject_clicked = st.button("❌ REJECT PLAN", use_container_width=True)

        # ---- APPROVE: full-width LIVE TEAM pipeline ----
        if approve_clicked:
            task = st.session_state.pending_task
            final_plan = st.session_state.get(
                f"plan_editor_{st.session_state.revisions}",
                st.session_state.pending_plan,
            )
            st.session_state.task_status = "GENERATING REPORT"
            started = time.time()

            review_input = (
                f"MISSION: approved task par Council review.\n\n"
                f"APPROVED TASK:\n{task}\n\n"
                f"APPROVED PLAN:\n{final_plan}\n\n"
                "Is task ka apne specialist role ke mutabiq review dein. "
                "External actions ya tools run karne ka claim na karein."
            )

            feed_post("Aliya", "Plan approve ho gaya — Council review round START.", "report")
            for nm in ("Semi", "Leva", "Heen"):
                set_agent_state(nm, "idle", "Standby")
            set_agent_state("Aliya", "done", "Plan team ko brief ho gaya")

            st.markdown(section_title(
                "LIVE MISSION — TEAM AT WORK",
                "har agent ka real-time status aur war room feed",
            ), unsafe_allow_html=True)
            board_ph = st.empty()
            feed_ph = st.empty()
            update_live(board_ph, feed_ph)

            council_findings = []
            failed_review = False
            review_agents = ("Semi", "Leva", "Heen")

            for idx, agent_name in enumerate(review_agents):
                a_info = AGENTS[agent_name]
                set_agent_state(agent_name, "working", "Approved plan review ho raha hai")
                update_live(board_ph, feed_ph)
                with st.status(
                    f"{a_info['icon']} {agent_name} review de raha hai...",
                    expanded=True,
                ) as status:
                    try:
                        agent_answer = ask_ai(a_info["prompt"], review_input)
                        if is_error_text(agent_answer):
                            raise RuntimeError(agent_answer)
                        council_findings.append(
                            f"## {agent_name} | {a_info['role']}\n{agent_answer}"
                        )
                        st.markdown(agent_answer)
                        if st.session_state.get("auto_speak", True):
                            render_voice_out(agent_answer, agent_name=agent_name, autoplay=True)
                        status.update(
                            label=(
                                f"✅ {agent_name} done "
                                f"({time.time() - started:.1f}s)"
                            ),
                            state="complete",
                            expanded=False,
                        )
                        set_agent_state(agent_name, "done", "Review deliver ho gaya")
                        feed_post(
                            agent_name,
                            "Review complete: " + agent_summary(agent_answer),
                            "status",
                        )
                    except Exception as exc:
                        failed_review = True
                        set_agent_state(agent_name, "error", "Review failed — retry chahiye")
                        feed_post(
                            agent_name,
                            f"Review fail hui ({exc.__class__.__name__}) — "
                            "Commander, dobara APPROVE kar ke retry karein.",
                            "alert",
                        )
                        st.markdown(f"⚠️ **{agent_name} review failed:** {exc}")
                        status.update(
                            label=f"⚠️ {agent_name} review failed",
                            state="error",
                            expanded=False,
                        )
                if idx < len(review_agents) - 1 and not failed_review:
                    nxt = review_agents[idx + 1]
                    handoff_post(
                        agent_name, nxt,
                        f"{agent_name} ke findings {nxt} ko transfer ho gaye",
                    )
                update_live(board_ph, feed_ph)

            if failed_review:
                st.session_state.task_status = "REPORT FAILED"
                log_activity("Council review failed — task pending, retry possible")
                set_agent_state("Aliya", "idle", "Awaiting retry order")
                st.session_state.council_messages.append({
                    "role": "assistant",
                    "content": (
                        "⚠️ **Commander, council review fail hui.** Task "
                        "pending hai — dobara APPROVE kar ke retry karein."
                    ),
                })
            else:
                # ---- TEAM SYNC round (cross-talk) ----
                if st.session_state.get("team_sync", True):
                    for nm in ("Semi", "Leva", "Heen"):
                        set_agent_state(nm, "working", "Team sync round — cross-talk")
                    update_live(board_ph, feed_ph)
                    try:
                        with st.status(
                            "🤝 TEAM SYNC — agents ek doosre ke findings par react kar rahe hain...",
                            expanded=True,
                        ) as sync_status:
                            sync_out = ask_ai(
                                SYNC_PROMPT,
                                review_input + "\n\nCOUNCIL MEMBER REVIEWS:\n"
                                + "\n\n".join(council_findings),
                            )
                            if is_error_text(sync_out):
                                raise RuntimeError(sync_out)
                            st.markdown("**Cross-talk messages:**")
                            for nm, line in parse_sync(sync_out):
                                feed_post(nm, line, "sync")
                                st.markdown(f"- **{AGENTS[nm]['icon']} {nm}:** {line}")
                            sync_status.update(
                                label=(
                                    "✅ Team sync complete "
                                    f"({time.time() - started:.1f}s)"
                                ),
                                state="complete",
                                expanded=False,
                            )
                        for nm in ("Semi", "Leva", "Heen"):
                            set_agent_state(nm, "done", "Sync round complete")
                        log_activity("Team sync round complete")
                    except Exception:
                        for nm in ("Semi", "Leva", "Heen"):
                            set_agent_state(nm, "done", "Review delivered")
                        feed_post(
                            "Aliya",
                            "Sync round API issue ki wajah se skip — seedha report par move.",
                            "alert",
                        )
                    update_live(board_ph, feed_ph)

                # ---- Final report by Aliya ----
                set_agent_state("Aliya", "working", "Final report synthesize ho rahi hai")
                feed_post("Aliya", "Sab findings mil gaye — final report synthesize kar rahi hoon.", "status")
                update_live(board_ph, feed_ph)
                try:
                    prefix = "👑 **Commander, Council ka final report:**\n\n"
                    aliya_prompt = AGENTS["Aliya"]["prompt"] + SYNTHESIS_SUFFIX
                    with st.chat_message("assistant"):
                        report = st.write_stream(
                            _prefixed(
                                ask_ai_stream(
                                    aliya_prompt,
                                    review_input + "\n\nCOUNCIL MEMBER REVIEWS:\n"
                                    + "\n\n".join(council_findings),
                                ),
                                prefix,
                            )
                        )
                    if is_error_text(report):
                        raise RuntimeError(report)

                    elapsed = round(time.time() - started, 1)
                    meta = (
                        f"\n\n---\n\n`⏱ {elapsed}s | 🧠 {current_model()}"
                        f" | ☎️ API CALLS: {st.session_state.api_calls}`"
                    )
                    st.session_state.last_report = report
                    st.session_state.reports_generated += 1
                    st.session_state.task_status = "REPORT READY"
                    st.session_state.council_messages.append({
                        "role": "assistant",
                        "content": prefix + report + meta,
                    })
                    log_activity(
                        "Approved plan report generated "
                        "(no system commands executed)"
                    )
                    set_agent_state("Aliya", "done", "Report Commander ko deliver ho gayi")
                    feed_post(
                        "Aliya",
                        f"Final report deliver complete — mission {elapsed}s mein close hua. 🎖️",
                        "report",
                    )
                    if st.session_state.get("auto_speak", True):
                        st.session_state["speak_now_report"] = True
                    st.session_state.pending_task = None
                    st.session_state.pending_plan = None
                    st.session_state.revisions = 0
                    st.session_state.pop("feedback_input", None)
                except Exception as exc:
                    st.session_state.task_status = "REPORT FAILED"
                    log_activity("Report generation failed — task pending")
                    set_agent_state("Aliya", "error", "Report generation failed")
                    feed_post(
                        "Aliya",
                        "Report generation fail hui — task pending hai, retry possible.",
                        "alert",
                    )
                    st.session_state.council_messages.append({
                        "role": "assistant",
                        "content": (
                            "⚠️ **Commander, report generation fail hui.** "
                            "Task pending hai — dobara APPROVE kar ke "
                            f"retry karein.\n\n{exc}"
                        ),
                    })

            update_live(board_ph, feed_ph, "MISSION CLOSED — FINAL TEAM STATUS")
            save_session()
            st.rerun()

        # ---- REQUEST CHANGES ----
        if changes_clicked:
            if feedback.strip():
                try:
                    set_agent_state("Aliya", "working", "Feedback par plan revise ho raha hai")
                    with st.status(
                        "🛠️ Aliya aapke feedback par plan revise kar rahi hai...",
                        expanded=True,
                    ) as status:
                        started = time.time()
                        revised = ask_ai(
                            PLAN_PROMPT,
                            f"CURRENT PLAN (revision {st.session_state.revisions}):\n"
                            f"{st.session_state.pending_plan}\n\n"
                            f"COMMANDER FEEDBACK:\n{feedback}\n\n"
                            "Feedback ko follow karte hue plan ka revised "
                            "version dein. Format same rakhein.",
                        )
                        st.markdown(revised)
                        status.update(
                            label=(
                                "✅ Plan revised "
                                f"({time.time() - started:.1f}s)"
                            ),
                            state="complete",
                            expanded=False,
                        )
                    st.session_state.pending_plan = revised
                    st.session_state.revisions += 1
                    st.session_state.task_status = "AWAITING APPROVAL"
                    set_agent_state("Aliya", "done", f"Revised plan ready (rev {st.session_state.revisions})")
                    feed_post(
                        "Aliya",
                        f"Plan revise ho gaya (revision #{st.session_state.revisions}) — Commander review karein.",
                        "report",
                    )
                    st.session_state.pop("feedback_input", None)
                    st.session_state.council_messages.append({
                        "role": "assistant",
                        "content": (
                            "✏️ Commander ke feedback par plan revise ho "
                            "gaya hai. Dobara review karein."
                        ),
                    })
                    log_activity("Plan revised per Commander feedback")
                except Exception as exc:
                    set_agent_state("Aliya", "error", "Plan revision failed")
                    st.session_state.council_messages.append({
                        "role": "assistant",
                        "content": f"⚠️ **Revision error:** {exc}",
                    })
                    log_activity("Plan revision failed")
                save_session()
                st.rerun()
            else:
                st.warning(
                    "Pehle feedback box mein likhein ke kya change chahiye."
                )

        # ---- REJECT ----
        if reject_clicked:
            st.session_state.pending_task = None
            st.session_state.pending_plan = None
            st.session_state.revisions = 0
            st.session_state.rejected_tasks += 1
            st.session_state.task_status = "REJECTED"
            st.session_state.pop("feedback_input", None)
            for nm in AGENTS:
                set_agent_state(nm, "idle", "Standby")
            feed_post(
                "Aliya",
                "Commander ne plan reject kar diya — koi execution nahi hui. Team standby par hai.",
                "alert",
            )
            st.session_state.council_messages.append({
                "role": "assistant",
                "content": (
                    "Commander, plan reject kar diya gaya. "
                    "Koi execution nahi hui."
                ),
            })
            log_activity("Commander rejected the proposed plan")
            save_session()
            st.rerun()

    # ---- Latest report ----
    if st.session_state.last_report:
        st.divider()
        st.markdown(section_title("LATEST COUNCIL REPORT", "approved task ka final output"), unsafe_allow_html=True)
        if st.session_state.pop("speak_now_report", False):
            if st.session_state.get("auto_speak", True):
                render_voice_out(st.session_state.last_report, agent_name="Aliya")
        st.markdown(st.session_state.last_report)
        if st.button("🔊 Report sunayein (pehla hissa)", use_container_width=True):
            render_voice_out(st.session_state.last_report, agent_name="Aliya")
        st.download_button(
            "⬇️ Download report",
            data=st.session_state.last_report,
            file_name=f"commander_council_report_{datetime.now():%Y%m%d_%H%M}.md",
            mime="text/markdown",
        )

# -------------------- TAB 3: TEAM FLOOR --------------------

with tabs[2]:
    st.markdown(section_title(
        "TEAM FLOOR",
        "live team board + war room feed — team ki asli working feel",
    ), unsafe_allow_html=True)

    st.markdown(live_head("AGENT STATUS BOARD — 4 MEMBERS") + team_board_html(), unsafe_allow_html=True)

    act1, act2 = st.columns(2)
    with act1:
        if st.button("🤝 TEAM BRIEFING (standup)", use_container_width=True):
            try:
                with st.status("🤝 Team standup chal raha hai...", expanded=True) as bstatus:
                    t0 = time.time()
                    brief_out = ask_ai(
                        BRIEF_PROMPT,
                        "Commander ne team briefing manga hai. Har member "
                        "apna current focus ek line mein de.",
                    )
                    if is_error_text(brief_out):
                        raise RuntimeError(brief_out)
                    st.markdown("**Team standup:**")
                    for nm, line in parse_sync(brief_out):
                        feed_post(nm, line, "brief")
                        st.markdown(f"- **{AGENTS[nm]['icon']} {nm}:** {line}")
                    bstatus.update(
                        label=f"✅ Briefing complete ({time.time() - t0:.1f}s)",
                        state="complete",
                        expanded=False,
                    )
                log_activity("Team standup briefing complete")
                save_session()
                st.rerun()
            except Exception as exc:
                st.warning(f"Briefing fail hui: {exc}")
    with act2:
        if st.button("🧹 Clear war room feed", use_container_width=True):
            st.session_state.team_feed = []
            save_session()
            st.rerun()

    st.divider()
    st.markdown(section_title(
        "WAR ROOM FEED",
        "agents ke live updates, handoffs, sync reactions — naye sab se upar",
    ), unsafe_allow_html=True)
    st.markdown(render_feed(st.session_state.team_feed, limit=30), unsafe_allow_html=True)

# -------------------- TAB 4: SYSTEM MONITOR --------------------

with tabs[3]:
    st.markdown(section_title("LOCAL SYSTEM MONITOR", "metrics isi computer ke hain — network telemetry nahi"), unsafe_allow_html=True)

    if psutil:
        cpu = psutil.cpu_percent(interval=0.4)
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage(str(Path.home().anchor or "/"))

        a, b, c = st.columns(3)
        with a:
            st.markdown(kpi_card("CPU USAGE", f"{cpu:.1f}%", "processor load", "🧮", "cyan"), unsafe_allow_html=True)
        with b:
            st.markdown(kpi_card("RAM USAGE", f"{mem.percent:.1f}%", "memory load", "🧩", "violet"), unsafe_allow_html=True)
        with c:
            st.markdown(kpi_card("SYSTEM DISK", f"{disk.percent:.1f}%", "storage used", "💾", "green"), unsafe_allow_html=True)

        st.markdown("**Resource utilization**")
        st.progress(min(int(cpu), 100), text=f"CPU {cpu:.1f}%")
        st.progress(min(int(mem.percent), 100), text=f"RAM {mem.percent:.1f}%")
        st.progress(min(int(disk.percent), 100), text=f"Disk {disk.percent:.1f}%")

        # --- Top processes ---
        st.markdown("**Top processes (CPU)**")
        try:
            procs = []
            for p in psutil.process_iter(["pid", "name", "cpu_percent"]):
                try:
                    procs.append(p.info)
                except Exception:
                    continue
            procs.sort(key=lambda x: x.get("cpu_percent") or 0.0, reverse=True)
            rows = [
                {
                    "PID": p.get("pid"),
                    "NAME": str(p.get("name") or "")[:28],
                    "CPU%": round(p.get("cpu_percent") or 0.0, 1),
                }
                for p in procs[:5]
            ]
            if rows:
                st.table(rows)
            else:
                st.caption("Process list available nahi hui.")
        except Exception as exc:
            st.caption(f"Process info nahi mil saki: {exc.__class__.__name__}")

        auto_refresh = st.checkbox("Auto-refresh (har 5 second)")
        if auto_refresh:
            time.sleep(5)
            st.rerun()
    else:
        st.warning(
            "psutil install nahi hai. Local CPU/RAM/Disk metrics enable karne "
            "ke liye venv mein `pip install psutil` run karein."
        )

    log_path = Path("security.log")
    st.markdown("### Local security.log")
    if log_path.exists():
        try:
            lines = log_path.read_text(
                encoding="utf-8", errors="replace"
            ).splitlines()
            if lines:
                st.code("\n".join(lines[-20:]), language="text")
                st.download_button(
                    "⬇️ Download security.log",
                    data=log_path.read_text(encoding="utf-8", errors="replace"),
                    file_name="security.log",
                )
            else:
                st.caption("security.log abhi empty hai.")
        except OSError as exc:
            st.error(f"Log read nahi ho saka: {exc}")
    else:
        st.caption("Project folder mein security.log nahi mili.")

# -------------------- TAB 5: ACTIVITY LOG --------------------

with tabs[4]:
    st.markdown(section_title("ACTIVITY TIMELINE", "council ke events — file mein save, refresh-safe"), unsafe_allow_html=True)

    if st.session_state.activity:
        for entry in st.session_state.activity:
            st.markdown(f"- `{entry}`")
    else:
        st.caption("Abhi koi activity record nahi hui.")

    if st.button("🗑️ Clear activity log", use_container_width=True):
        st.session_state.activity = []
        save_session()
        st.rerun()

# ================= FOOTER =================

st.divider()
st.markdown(
    f"<div class='foot'>COMMANDER CYBER COMMAND DOME {APP_VERSION} <span>•</span> "
    f"NEURAL OPS <span>•</span> TEAMWORK <span>•</span> AUTHORITY <span>•</span> INTELLIGENCE</div>",
    unsafe_allow_html=True,
)
