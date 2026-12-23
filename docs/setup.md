# Windows-Friendly Setup & Deployment Guide

## 1. Local Environment Setup (PowerShell)

### Install Tools
If `node` or `python` are not yet installed, you can install them via `winget` in PowerShell:
```powershell
winget install OpenJS.NodeJS.LTS
winget install Python.Python.3.12
```
Close and reopen VS Code / PowerShell after installation, then verify:
```powershell
node --version
npm --version
python --version
```

### Database (Supabase)
1. Create a new Supabase project at https://supabase.com/dashboard.
2. Open **SQL Editor**, paste [`database/schema.sql`](../database/schema.sql), and run it.
3. Under **Authentication → URL Configuration**, add:
   - Site URL: `http://localhost:3000`
   - Redirect URLs: `http://localhost:3000/auth/callback`
4. Copy Project URL, `anon` key, and (for backend account deletion) `service_role` key from **Project Settings → API**.

### Backend (FastAPI + ML)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item ..\.env.example .env
# Edit backend\.env with your keys
python ..\scripts\train_model.py
python ..\scripts\evaluate_model.py
pytest
uvicorn main:app --reload --port 8000
```

### Frontend (Next.js)
```powershell
cd frontend
npm install
Copy-Item ..\.env.example .env.local
# Edit frontend\.env.local keeping ONLY NEXT_PUBLIC_* variables
npm run dev
```

## 2. Deployment

### Backend on Render
- Connect the repo to Render and point to `backend/render.yaml` (or root directory `backend`).
- Build command: `pip install -r requirements.txt && python ../scripts/train_model.py`
- Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Set `ALLOWED_ORIGINS` to your Vercel domain (e.g., `https://your-app.vercel.app`).

### Frontend on Vercel
- Import the repo into Vercel with **Root Directory** set to `frontend`.
- Add environment variables:
  - `NEXT_PUBLIC_SUPABASE_URL`
  - `NEXT_PUBLIC_SUPABASE_ANON_KEY`
  - `NEXT_PUBLIC_API_URL` (your deployed Render/Railway URL)
- Update Supabase **Authentication → Redirect URLs** to include `https://your-app.vercel.app/auth/callback`.
