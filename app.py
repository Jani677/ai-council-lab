"""
👑 COMMANDER AI COUNCIL — v5.4 "NEON CYBER COMMAND"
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
APP_VERSION = "v5.4"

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
    page_title="COMMANDER | NEON CYBER COMMAND",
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

/* ===== v5.4 NEON CYBER COMMAND VISUAL SYSTEM ===== */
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
        tiles.append(f"""
<div class="ttile st-{state}">
  <div class="tt-top">
    <div class="tt-ava">{info['icon']}</div>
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
TTS_VOICE_OPTIONS = {
    "Pakistani Urdu — Female (Uzma)": {
        "voice": "ur-PK-UzmaNeural", "fallback_lang": "ur", "label": "Pakistani Urdu female neural voice",
    },
    "English — Female (Aria)": {
        "voice": "en-US-AriaNeural", "fallback_lang": "en", "label": "English female neural voice",
    },
}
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


def _edge_tts_audio_bytes(text, voice):
    """Microsoft Edge neural TTS ko MP3 bytes mein synthesize karta hai."""
    async def collect_audio():
        communicate = edge_tts.Communicate(
            text=text,
            voice=voice,
            rate="-6%",
            volume="+0%",
            pitch="+0Hz",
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


def tts_audio_bytes(text, lang=None):
    """Prefer Urdu/English neural voices; keep gTTS as an offline-package fallback."""
    if not text:
        raise RuntimeError("TTS ke liye text khaali hai")
    mode = _speech_language_for_text(text)
    voice_config = TTS_VOICE_OPTIONS[
        "English — Female (Aria)" if mode == "English"
        else "Pakistani Urdu — Female (Uzma)"
    ]

    if edge_tts is not None:
        return _edge_tts_audio_bytes(text, voice_config["voice"])

    if gTTS is not None:
        mp3_fp = io.BytesIO()
        gTTS(text=text, lang=voice_config["fallback_lang"], slow=False).write_to_fp(mp3_fp)
        return mp3_fp.getvalue()

    raise RuntimeError("TTS engine missing — `pip install edge-tts gTTS` chalayein.")


def render_voice_out(text, autoplay=True):
    """Current reply language ke mutabiq natural neural voice play karta hai."""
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
        if edge_tts is not None:
            voice_label = "Uzma • Pakistani Urdu" if mode != "English" else "Aria • English"
        else:
            voice_label = "Google TTS • Urdu fallback" if mode != "English" else "Google TTS • English fallback"
        with st.spinner(f"🔊 {voice_label} voice tayyar ho rahi hai..."):
            data = tts_audio_bytes(clean)
        try:
            st.audio(data, format="audio/mp3", autoplay=autoplay)
        except TypeError:
            st.audio(data, format="audio/mp3")
        st.caption(
            f"🔊 Voice: {voice_label}. Agar auto-play na ho to ▶ PLAY dabayein."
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
        help="Urdu select karein to Urdu script + Pakistani female voice. English select karein to English reply + English female voice.",
    )
    st.session_state.stt_lang = "en-US" if response_mode == "English" else "ur-PK"
    if response_mode == "English":
        speaker_caption = "Aria (English female)" if edge_tts is not None else "Google TTS English fallback"
        st.caption(f"🎙 Mic: English • 🔊 Speaker: {speaker_caption}")
    else:
        speaker_caption = "Uzma (Pakistani Urdu female)" if edge_tts is not None else "Google TTS Urdu fallback"
        st.caption(f"🎙 Mic: Urdu (Pakistan) • 🔊 Speaker: {speaker_caption}")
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
            render_voice_out(sample, autoplay=True)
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
                    st.markdown("- **Edge Neural TTS:** READY — Pakistani/English female voices")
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
                    "Urdu reply Urdu script mein generate hota hai aur Uzma neural voice se bola jata hai. "
                    "English select karne par reply aur voice dono English ho jate hain. Browser auto-play block kare to ▶ PLAY dabayein."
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
    f"BUILD {APP_VERSION} NEON CYBER",
]
_tk = "".join(f'<span class="tk-item"><i></i>{t}</span>' for t in ticker_items)
st.markdown(
    f'<div class="ticker"><div class="ticker-track">{_tk}{_tk}</div></div>',
    unsafe_allow_html=True,
)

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

cols = st.columns(4)
for col, (name, info) in zip(cols, AGENTS.items()):
    live = st.session_state.agent_live_status.get(name) or {}
    lstate = live.get("state", "idle")
    ltask = html.escape(str(live.get("task") or "Standby")[:34])
    chip_cls, chip_lbl = CARD_CHIP_MAP.get(lstate, ("alive-idle", "STANDBY"))
    with col:
        st.markdown(f"""
<div class="acard">
  <div class="acard-top">
    <div class="ava">{info['icon']}</div>
    <div class="alive {chip_cls}"><i></i>{chip_lbl}</div>
  </div>
  <div class="aname">{html.escape(name.upper())}</div>
  <div class="arole">{html.escape(info['role'])}</div>
  <div class="atask">▸ {ltask}</div>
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

    st.markdown(
        f"""<div class="panel">
        <span style="font-size:26px">{info['icon']}</span>
        <b style="color:{info['color']};font-family:'Chakra Petch',sans-serif;letter-spacing:.1em">{selected_agent.upper()}</b>
        <div class="small-muted">{info['role']}</div></div>""",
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
            render_voice_out(last_msg["content"])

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
                render_voice_out(last_msg["content"])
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
                render_voice_out(st.session_state.last_report)
        st.markdown(st.session_state.last_report)
        if st.button("🔊 Report sunayein (pehla hissa)", use_container_width=True):
            render_voice_out(st.session_state.last_report)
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
    f"<div class='foot'>COMMANDER NEON CYBER {APP_VERSION} <span>•</span> "
    f"NEURAL OPS <span>•</span> TEAMWORK <span>•</span> AUTHORITY <span>•</span> INTELLIGENCE</div>",
    unsafe_allow_html=True,
)
