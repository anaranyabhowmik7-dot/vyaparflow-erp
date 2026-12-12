# VyaparFlow OS — Wholesale ERP, GST Billing & Digital Khata

## 1. Run Locally Offline on Windows (Zero DLL Blocks)
1. **Start Backend (`backend/server.py`)**:
   ```powershell
   cd backend
   py server.py
   ```
   Starts at `http://127.0.0.1:8000` and initializes a clean `vyaparflow.db` SQLite database.

2. **Start Frontend (`frontend/`)**:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
   Open `http://localhost:3000/signup` to register your wholesale business.

## 2. Cloud Deployment (Neon PostgreSQL + Render + Vercel)
- **Backend (Render)**: Root Directory = `backend`, Build Command = `pip install -r requirements.txt`, Start Command = `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Frontend (Vercel)**: Root Directory = `frontend`, Environment Variable `NEXT_PUBLIC_API_URL` = your Render URL (e.g., `https://vyaparflow-api-uqt9.onrender.com`)
