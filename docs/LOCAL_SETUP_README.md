# Nova

Phase 1 architecture scaffold for a modular AI desktop application.

## Structure

- backend: FastAPI app with modular routes, services, config, logging, and schema support
- frontend: React + Vite client using a shared Axios instance and backend health hook
- electron: Electron shell with context isolation, disabled node integration, and a secure preload bridge

## Getting started

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Electron

```bash
cd electron
npm install
npx electron .
```
