# 👑 COMMANDER AI PRO LAB — LIVE DEPLOYMENT GUIDE (Roman Urdu)

Ye folder ready hai — app ko **har jagah** (mobile, laptop, office) use karne ke
liye. Neeche **2 raste** hain. Pehla raste **best + free + 10 minute** wala hai.

> ⚠️ IMPORTANT SACH: Firebase **akela** Streamlit app host NAHI kar sakta —
> Firebase sirf static websites (HTML/CSS/JS) serve karta hai. Streamlit ko
> Python server chahiye. Isliye:
> - **Option A** = Streamlit ka apna cloud (recommended — free, simple)
> - **Option B** = Firebase Hosting ke PEECHHE Google Cloud Run container
>   (Firebase ka naam rahega, lekin setup zyada hai + billing account chahiye)

---

## 📁 Ye folder mein kya hai

| File | Kab use hota hai |
|---|---|
| `app.py` | App ka poora code (v5.0 PRO LAB + Voice + cloud-secrets support) |
| `requirements.txt` | Python packages (Streamlit Cloud isse khud install karega) |
| `.streamlit/config.toml` | Cloud theme config |
| `.gitignore` | Ye batata hai GitHub par kya upload NAHI karna |
| `Dockerfile`, `firebase.json`, `.firebaserc`, `deploy_firebase.bat` | Sirf **Option B** (Firebase) ke liye |
| `DEPLOY_GUIDE.md` | Ye hi guide |

---

## ✅ OPTION A — STREAMLIT CLOUD (RECOMMENDED: free, 10 minute, sabse asaan)

### Step 1 — GitHub account (agar nahi hai)
1. https://github.com par jao → **Sign up** (free)
2. Login kar ke top-right **+** → **New repository**
3. Naam: `ai-council-lab` → **Public** select karo → **Create repository**

### Step 2 — Files upload karo (git ki zaroorat NAHI, browser se hota hai)
1. Repository page par **"uploading an existing file"** link par click karo
   (ya **Add file → Upload files**)
2. Ye 4 files drag-drop karo: `app.py`, `requirements.txt`,
   `.streamlit/config.toml`, `.gitignore`
   ⚠️ `.streamlit` folder bhi zaroor ho — config.toml uske andar hona chahiye
   (config.toml ko drag karte waqt Windows par folder structure banta hai)
3. Neeche **Commit changes** par click karo

### Step 3 — Streamlit Cloud par deploy
1. https://share.streamlit.io par jao → **Sign in with GitHub**
2. **Create app** (ya New app) → **Paste GitHub URL** → `username/ai-council-lab`
3. Main file path: `app.py` → App URL apni marzi ka rakho
   (jaise `commander-lab` → URL banega `commander-lab.streamlit.app`)
4. **Deploy** dabao — 2-5 minute build hoga

### Step 4 — API key daalo (BOHOT ZAROORI!)
1. Deploy hone ke baad app ke neeche **Manage app** → **Secrets**
2. Ye paste karo (apni REAL key ke sath):
   ```toml
   OPENROUTER_API_KEY = "sk-or-v1-yahan-apni-key"
   ```
3. Save karo — app khud restart ho jayega aur AI chalu ho jayega

### 🎉 DONE!
- URL hamesha chalega: `https://aap-ka-naam.streamlit.app`
- Mobile / laptop / koi bhi browser — bas link share karo
- **Mic + Voice bhi chalega** (browser mic permission allow karna)

### Local `.env` ka kya hoga?
- Local PC par pehle jaisa `.env` chalega — kuch change nahi karna
- Cloud par `.env` upload NAHI hota, key **Secrets** se aati hai
  (app dono support karta hai)

### Zaroori notes (Option A)
- App ki memory par session save hota hai — Streamlit Cloud app idle hone par
  so jata hai, dobara kholne par fresh start (chat history cloud par reset ho
  sakti hai — ye normal hai)
- Free tier: unlimited viewers, 1 GB memory — personal use ke liye kaafi
- App update karna = GitHub par nayi file upload → Streamlit khud re-deploy

---

## 🔥 OPTION B — FIREBASE HOSTING + CLOUD RUN (jab "Firebase" hi chahiye)

### Pehle ye install hona chahiye (ek dafa)
1. **Node.js LTS**: https://nodejs.org → install
2. **gcloud CLI**: https://cloud.google.com/sdk/docs/install → install
3. Google account par **billing enable** (free tier milta hai, lekin card add karna parega)
4. https://console.firebase.google.com → **Add project** → naam: `commander-ai-lab`

### Deploy chalao
1. Is deploy folder ko kholein (app.py wahan hona chahiye)
2. `.firebaserc` file kholein aur `commander-ai-lab` ko apne REAL project ID se
   replace karein
3. Terminal/CMD mein folder ke andar:
   ```bat
   deploy_firebase.bat
   ```
4. Script khud sab karega: login → APIs → Docker build → Cloud Run → Hosting
5. Final URL: `https://commander-ai-lab.web.app`

### Option B notes
- Region `asia-southeast1` (Singapore) rakha hai — Pakistan/India ke liye fast
- Cloud Run free tier: 2 million requests/month tak free (billing phir bhi
  enable karna zaroori hai Google ki policy hai)
- `firebase.json` ka `rewrites` section app ko Hosting URL se Cloud Run tak
  jodata hai
- Ek aur file chahiye hosting folder ke liye: `web/index.html` (bas khali
  page — URL app par redirect ho jata hai). Agar firebase deploy error de
  "public folder empty" to `web` naam ka folder bana ke usme khali
  `index.html` daal dein:
  ```html
  <!doctype html><html><head><meta http-equiv="refresh" content="0;url=/app">
  </head><body>Redirecting…</body></html>
  ```

---

## 🔐 SECURITY RULES (har option ke liye)
1. `.env` file GitHub par **KABHI** upload nahi karni — `.gitignore` ne block
   kiya hai, magar khud bhi check kar lena
2. Agar key kabhi public ho jaye: https://openrouter.ai/settings/keys par jao
   → **Revoke** karo → nayi key banao
3. App URL public hai — jo bhi link khol sakta hai. Personal use ke liye
   Streamlit Cloud mein **Manage app → Sharing** se viewer restrict kar sakte ho

## 📱 Voice cloud par chalega?
- ✅ Mic input (st.audio_input) — cloud URL par bhi kaam karta hai
- ✅ STT (Google free web speech) + TTS (gTTS) — internet-based, chalega
- ⚠️ Pehli baar browser mic permission poochhega — **Allow** karna

## 🆘 Common problems
| Problem | Hal |
|---|---|
| Deploy ke baad "API ERROR / no key" | Step 4 secrets sahi paste karein, quotes rakhein |
| App sleep ho gaya (Option A) | Manage app → Restart, ya URL dobara kholein |
| Firebase deploy: permission denied | `firebase login` dobara, `gcloud auth login` bhi chalao |
| Streamlit build fail | requirements.txt yaad se upload karna, version `>=1.40` hai |
| Mic nahi chala | URL **https** par hona chahiye (Streamlit Cloud/Firebase de dete hain) |
