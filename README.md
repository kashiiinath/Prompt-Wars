# MISSION X
### One Prompt. Multiple Agents. Real Execution.

MISSION X is an autonomous multi-agent AI execution platform built with **Google Agent Development Kit (ADK)**, **Google Gemini (`gemini-2.5-flash`)**, **FastAPI**, **Next.js**, **Firebase Authentication**, and **Cloud Firestore**.

## Multi-Agent Architecture

- **MISSION COMMANDER** (`MISSION_COMMANDER`): Root orchestrator managing the lifecycle (`MISSION_CREATED → UNDERSTANDING → RESEARCH → PLANNING → DELEGATION → EXECUTION → VERIFICATION → COMPLETED`), retries, replanning, and final report synthesis.
- **ORACLE** (`ORACLE`): Research agent using Google Search grounding (`google_search`) to gather facts, constraints, and source URLs.
- **STRATEGIST** (`STRATEGIST`): Planning agent producing structured JSON `StrategistPlan` DAGs with priorities, effort estimates, and tool assignments.
- **NEXUS** (`NEXUS`): Execution agent invoking allowlisted, schema-validated tools to produce schedules, checklists, announcements, and documents.
- **SENTINEL** (`SENTINEL`): Verification agent auditing deliverables and triggering bounded retries or replanning if gaps are detected.

## Local Development

### 1. Backend (FastAPI + Google ADK)

```bash
cd backend
cp .env.example .env
# Edit backend/.env and set GOOGLE_API_KEY=your_gemini_api_key
uv sync --extra dev
uv run uvicorn app.main:app --reload --port 8080
```

Run backend tests:
```bash
cd backend
uv run pytest -v
```

### 2. Frontend (Next.js + Tailwind + Framer Motion)

```bash
cd frontend
cp .env.example .env.local
# Optionally add your Firebase Web App credentials in frontend/.env.local
npm install
npm run dev
```

Open http://localhost:3000.

## Deployment

### Backend on Google Cloud Run
```bash
cd backend
gcloud run deploy mission-x-backend \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_MODEL=gemini-2.5-flash,ENABLE_CLOUD_LOGGING=true \
  --set-secrets GOOGLE_API_KEY=GEMINI_API_KEY:latest
```

### Firestore Security Rules
```bash
firebase deploy --only firestore:rules
```

### Frontend on Firebase App Hosting
Update `frontend/apphosting.yaml` with your Cloud Run backend URL and deploy via Firebase App Hosting.

