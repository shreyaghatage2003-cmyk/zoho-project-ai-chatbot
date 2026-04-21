# Setup & Run Guide

## 1. Kill stuck processes (if needed)

Open Task Manager → Details → kill any `python.exe` or `uvicorn.exe`.

---

## 2. Add your credentials to `backend/.env`

```env
ZOHO_CLIENT_ID=        ← from https://api-console.zoho.com
ZOHO_CLIENT_SECRET=    ← from https://api-console.zoho.com
OPENAI_API_KEY=        ← from https://platform.openai.com
SECRET_KEY=any-random-32-char-string
```

### Register Zoho OAuth App
1. Go to https://api-console.zoho.com → Add Client → Server-based Applications
2. Set Redirect URI: `http://localhost:8000/auth/callback`
3. Copy Client ID + Secret into `.env`

---

## 3. Run

**Option A — double-click the bat files:**
- `run_backend.bat` (Terminal 1)
- `run_frontend.bat` (Terminal 2)

**Option B — manual:**
```bash
# Terminal 1 (from project root)
backend\.venv\Scripts\python backend\start.py

# Terminal 2
cd frontend
npm run dev
```

---

## 4. Open http://localhost:3000

Click **Sign in with Zoho** → authorize → chat.

---

## Try these conversations
- `What projects do I have?`
- `Show tasks for the first one`  ← uses short-term memory
- `Create a task called API Integration`  ← triggers HIL confirm
- `Delete task #123`  ← requires explicit yes/no
- `Who has the most tasks?`

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `No module named backend` | Run from project root, not inside `backend/` |
| OAuth callback error | Redirect URI in Zoho console must be exactly `http://localhost:8000/auth/callback` |
| No portal found | Your Zoho account needs an active Projects portal |
| Frontend blank | Start backend first, then refresh |
| Shell frozen | Kill `python.exe` in Task Manager, open a fresh terminal |
