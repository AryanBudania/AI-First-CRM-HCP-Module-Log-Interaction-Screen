# AI-First HCP CRM — Log Interaction Module

See [DESIGN.md](./DESIGN.md) for the full write-up on the LangGraph agent's
role and its tools.

## Structure

```
backend/    FastAPI + LangGraph + SQLAlchemy
frontend/   React + Redux Toolkit
DESIGN.md   Written answers to the assignment's conceptual questions
```

## Backend setup

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in DATABASE_URL and GROQ_API_KEY
# Groq key: create one at https://console.groq.com/keys
uvicorn app.main:app --reload --port 8000
```

Requires a running Postgres or MySQL instance matching `DATABASE_URL`.
Tables are auto-created on startup via `Base.metadata.create_all`.

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api/*` to `http://localhost:8000` (see `vite.config.js`).

## API surface

- `POST /api/interactions` — create an interaction from the structured form
- `GET /api/interactions` — list interactions
- `GET /api/interactions/{id}` — fetch one
- `PATCH /api/interactions/{id}` — edit fields (writes an audit log)
- `POST /api/chat` — send a message to the LangGraph agent (drives both the
  conversational logging box and the AI Assistant side panel)

## Notes on scope

This is a focused implementation of the Log Interaction screen described in
the assignment, not a full CRM. It's built to demonstrate the required
pattern end-to-end — React/Redux UI, FastAPI, a real LangGraph agent with
tools backed by a real DB, and Groq-hosted models — rather than to be
production-hardened (e.g. chat session state is in-memory, auth is out of
scope).
# AI-First-CRM-HCP-Module-Log-Interaction-Screen
