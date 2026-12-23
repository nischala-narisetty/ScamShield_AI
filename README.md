# ScamShield AI

**Regional Language Scam Intelligence & Cyber Safety Platform**

> *"Detect the Scam Before It Detects You."*

A full-stack cybersecurity hackathon prototype built for the problem statement:
**"Scam Message Detection for Telugu and Code-Mixed Text."**

ScamShield AI detects, explains, and helps users respond safely to fraudulent messages and phishing links written in **English**, **Telugu Unicode script (`తెలుగు`)**, **Roman Telugu**, and **Telugu-English code-mixed text**.

---

## Disclaimer

ScamShield AI is an **assistance and educational prototype**. It cannot guarantee that any message, phone call, or URL is completely safe or fraudulent. For active financial fraud in India, immediately contact your bank, call the **National Cyber Crime Helpline at 1930**, or report at **cybercrime.gov.in**.

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 15 (App Router), TypeScript, Tailwind CSS, shadcn-style UI, Framer Motion, Lucide React, Recharts, React Hook Form, Zod |
| Backend | Python, FastAPI, Pydantic v2, Scikit-learn, Pandas, NumPy, httpx, tldextract |
| ML Pipeline | Word + Char-wb TF-IDF + Logistic Regression (GroupShuffleSplit) + Bilingual Rule Engine (modular interface ready for XLM-RoBERTa) |
| Database & Auth | Supabase PostgreSQL, Supabase Auth, Row Level Security (RLS) |
| Optional Integrations | Google Safe Browsing API v4, OpenAI-compatible LLM API, Hugging Face Transformers |
| Deployment | Frontend → Vercel · Backend → Render / Railway · Database → Supabase |

---

## Features

- **Landing Page** — Animated shield, floating Telugu/Roman-Telugu threat cards, all 9 product sections, disclaimer, dark/light theme toggle.
- **Real Supabase Authentication** — Register, login, logout, forgot/reset password, email verification callback, session persistence, protected routes.
- **Personalized Dashboard** — Real database-derived statistics (zeros + onboarding for new accounts, never fabricated numbers), personal Recharts analytics, recent scans, rotating bilingual safety tips.
- **AI Message Scanner** — Unicode & spelling normalization, EN/TE/Roman-TE/code-mixed detection, ML + bilingual rule fusion, defensive-context recognition (won't falsely flag *"do not share OTP"* warnings), suspicious phrase highlighting, English + Telugu explanations, PDF/print & copy export, feedback dialog.
- **Link Trust Analyzer** — Actual registered domain extraction (handles multi-part suffixes like `.co.in`), deceptive subdomain detection (`sbi.co.in.fake-login.com` → `fake-login.com`), IP URLs, shorteners, homograph/punycode checks, HTTPS explanation, server-side Google Safe Browsing API v4 integration, SSRF protection.
- **Ask Before You Click** — Fuses message risk + URL risk with a high-risk alert banner.
- **Cyber Safety Assistant & Link Verification Mode** — Supports English, Telugu, Roman Telugu, and code-mixed chat. Context-aware of latest scan, persists chat sessions in Supabase, uses external LLM when configured or transparently labels its local intent-based safety fallback.
- **Threat Intelligence & Education** — Personal scan charts + language breakdown + Telugu/UPI/OTP/Link safety guides.
- **Scan History & Saved Reports** — Search, filter by risk/type/language, sort, delete single/all, CSV export (formula-injection safe), PDF/print export, privacy opt-out to stop storing raw message text.
- **Profile & Settings** — Non-sensitive preferences only, theme, notifications, privacy switch, export, clear history, account deletion (requires `SUPABASE_SERVICE_ROLE_KEY` on backend).

---

## Quick Start (Windows PowerShell — No Bash Required)

### Prerequisites
1. **Node.js LTS** (18+ or 20+): https://nodejs.org/
2. **Python 3.11 or 3.12**: https://www.python.org/downloads/ (check *"Add Python to PATH"*)
3. **Supabase account & project** (free tier works): https://supabase.com/

Verify installation in PowerShell:
```powershell
node --version
npm --version
python --version
```

### 1. Set Up Supabase Database
1. Open your Supabase project → **SQL Editor** → **New Query**.
2. Paste the contents of [`database/schema.sql`](database/schema.sql) and click **Run**.
3. This creates `profiles`, `scans`, `chat_sessions`, `chat_messages`, `feedback`, and `saved_reports`, all indexes, the `handle_new_user()` trigger, and strict Row Level Security (RLS) policies.

### 2. Configure Environment Variables
Copy `.env.example` into two separate files:
```powershell
Copy-Item .env.example backend\.env
Copy-Item .env.example frontend\.env.local
```
- In `frontend\.env.local`, keep **only** `NEXT_PUBLIC_*` keys (`NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_API_URL=http://localhost:8000`). **Never put `SUPABASE_SERVICE_ROLE_KEY` in `frontend\.env.local`.**
- In `backend\.env`, fill in `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and optionally `SUPABASE_SERVICE_ROLE_KEY`, `GOOGLE_SAFE_BROWSING_API_KEY`, and `LLM_API_KEY`.

### 3. Set Up & Train Backend (PowerShell Terminal 1)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Train the experimental bilingual TF-IDF + Logistic Regression baseline
python ..\scripts\train_model.py
python ..\scripts\evaluate_model.py

# Run backend unit & API tests
pytest

# Start FastAPI server
uvicorn main:app --reload --port 8000
```
Health check: http://localhost:8000/api/health · Swagger docs: http://localhost:8000/docs

### 4. Set Up & Run Frontend (PowerShell Terminal 2)
```powershell
cd frontend
npm install
npm run dev
```
Open: http://localhost:3000

---

## Optional Integrations & Transparent Fallbacks

| Variable | Required? | Behavior when unset |
|----------|-----------|---------------------|
| `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Yes (for auth & history) | App shows a setup notice banner; scanner/link analyzer/chatbot still work directly against FastAPI. |
| `SUPABASE_SERVICE_ROLE_KEY` | Optional (backend only) | Required only for permanent `DELETE /api/account`. |
| `GOOGLE_SAFE_BROWSING_API_KEY` | Optional (backend only) | Reports `"Unverified"` and applies full static URL & lookalike analysis. |
| `LLM_API_KEY` | Optional (backend only) | Chatbot transparently labels responses as `local-safety-fallback` using deterministic rules & official Indian reporting guidance (`1930` / `cybercrime.gov.in`). |
| Trained `.joblib` model | Recommended | Run `python scripts/train_model.py`. Without it, backend transparently reports `rule-engine-fallback-v1`. |

---

## Folder Structure

```
ScamShield_AI/
├── backend/
│   ├── app/
│   │   ├── api/routes.py
│   │   ├── core/{config,logging,security}.py
│   │   ├── ml/{classifier,indicators}.py
│   │   ├── models/                 # Trained artifacts land here
│   │   ├── schemas/                # Pydantic models
│   │   ├── services/               # message/url/combined/chat/supabase
│   │   └── utils/                  # Telugu NLP & URL parsing
│   ├── tests/                      # Automated pytest suite
│   ├── main.py
│   ├── render.yaml
│   └── requirements.txt
├── data/
│   ├── scam_messages.csv           # 72 EN/TE/Roman-TE/code-mixed scam samples
│   └── legitimate_messages.csv     # 72 EN/TE/Roman-TE/code-mixed legit samples
├── database/
│   ├── migrations/001_initial_schema.sql
│   ├── schema.sql
│   └── seed.sql
├── docs/
│   ├── api_documentation.md
│   ├── architecture.md
│   └── setup.md
├── frontend/
│   └── src/
│       ├── app/                    # Landing, auth, and (app) dashboard pages
│       ├── components/             # UI, layout, landing, scanner, charts
│       ├── hooks/                  # useAuth, useToast
│       ├── lib/                    # API client, Supabase SSR, Zod, CSV/PDF
│       └── types/
├── scripts/
│   ├── preprocess_data.py
│   ├── train_model.py
│   └── evaluate_model.py
├── .env.example
└── README.md
```

---

## Known Limitations

- The included dataset (`144` representative samples) is an **experimental hackathon prototype dataset**. Holdout metrics do not prove real-world generalization; expand with consented real-world corpora before production deployment.
- Multilingual transformer inference (`xlm-roberta-base`) is wired as a modular option in `classifier.py` but disabled by default to keep local Windows installs lightweight.
- Google Safe Browsing and generative LLM chat require user-supplied API keys.

---

## Hackathon Presentation Demo Flow (3–4 Minutes)

1. **Landing Page** — Show the animated shield, floating Roman Telugu threat card, and clear regional focus.
2. **AI Message Scanner** — Click **"Roman Telugu KYC Scam"** → highlight exact phrases (`ivala block avuthundi`, `KYC update`, `OTP enter cheyyandi`), toggle **Telugu explanation (`తెలుగు`)**, show actual domain `fake-login.com`.
3. **False-Positive Resilience** — Click **"Legitimate Bank OTP Warning"** → show how defensive context prevents falsely flagging genuine bank safety alerts.
4. **Link Trust Analyzer** — Inspect `https://sbi.co.in.fake-login.com/kyc` and `http://192.168.1.50:8080/yono-login`; explain why HTTPS ≠ legitimacy.
5. **Ask Before You Click** — Run combined message + URL fusion and highlight the red warning banner.
6. **Cyber Safety Assistant** — Ask `"Naku OTP adigaru, em cheyyali?"` and `"I lost money to a scam. What should I do immediately?"` (shows `1930` & `cybercrime.gov.in` + transparent fallback badge).
7. **Dashboard & Privacy** — Show real database-derived charts, toggle **"Store raw message text"** off in Settings, and export CSV/PDF.
