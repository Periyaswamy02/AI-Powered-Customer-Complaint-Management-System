# AI-Powered Customer Complaint Management System

This repository contains an AI-assisted customer complaint management system with separate backend and frontend applications.

## Repository structure

- `aivoa-backend/` - FastAPI backend for complaint intake, document ingestion, AI extraction, and conversational edit flows.
- `aivoa-frontend/` - React + Vite frontend with a two-pane UI: complaint form on the left and AI assistant on the right.

## Getting started

### Backend

1. Open a terminal and change into the backend directory:

```bash
cd aivoa-backend
```

2. Create and activate the Python virtual environment:

```bash
python3 -m venv env
source env/bin/activate
```

3. Install Python dependencies:

```bash
pip install -r requirements.txt
```

4. Configure environment variables:

- Copy or create `.env` and add required values such as `DATABASE_URL` and `GROQ_API_KEY`.

5. Run the FastAPI server:

```bash
uvicorn app.main:app --reload --port 8000
```

### Frontend

1. Open a new terminal and change into the frontend directory:

```bash
cd aivoa-frontend
```

2. Install npm dependencies:

```bash
npm install
```

3. Start the development server:

```bash
npm run dev
```

4. Open the app in the browser at `http://localhost:5173`.

> The frontend expects the backend to be running on `http://localhost:8000`.

## Notes

- The backend uses SQLAlchemy and auto-creates database tables on startup.
- The frontend uses Redux Toolkit and SSE-style streaming for ingestion progress updates.
- This repo is designed as an assessment/demo project, not a production-ready deployment.

## Useful links

- Backend README: `aivoa-backend/README.md`
- Frontend README: `aivoa-frontend/README.md`
