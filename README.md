# DocuForge AI

DocuForge AI is a full-stack document-generation application for turning
content, formatting rules, and optional reference documents into PDF and DOCX
reports.

## Source-backed application shape

- FastAPI backend in `backend/`.
- React + Vite frontend in `frontend/`.
- Firebase Authentication and Firestore report storage.
- PDF/DOCX generation and optional AI-assisted generation.
- Single-server mode can serve the built frontend from the FastAPI process.

## Current Verification Status

Build, test, and live Firebase/provider claims are unverified in this audit.

On 2026-12-24, the planned Python dependency install failed on Python 3.14:

- `python -m pip install -r backend/requirements.txt`
- Pinned `numpy==2.1.2` attempted a source build.
- The Windows build reported `stdalign.h` missing.
- This is an environment/build blocker, not a successful backend test result.

No DocuForageAI build, test, Firebase, provider, or live deployment check is
claimed as passed here.

## Known limitations

- `GET /files/{filename}` in `backend/routes/report_routes.py` is source-visible
  without `Depends(verify_token)`. Authentication/authorization for file
  downloads remains a tracked backlog item.
- Live Firebase Admin, Firestore, provider, and generated-file behavior remains
  unverified.
- The 2026-12-24 Python 3.14 environment cannot currently install the pinned
  NumPy requirement.

## Setup

The detailed setup instructions below are retained for reference. Follow them
only after confirming the Python/NumPy compatibility and Firebase/provider
configuration for your environment.

### Prerequisites

- Python 3.11 or newer
- Node.js 18 or newer
- Firebase project and Admin credentials for live use

### Backend

```powershell
python -m venv venv
& .\venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

### Frontend

```powershell
Set-Location frontend
npm install
npm run build
Set-Location ..
```

## Environment variables

Names only:

- `GROQ_API_KEY`
- `OPENROUTER_API_KEY`
- `COHERE_API_KEY`
- `ALLOWED_ORIGINS`
- `MAX_CONTENT_CHARS`
- `RENDER_VALIDATION_PROFILE`
- `AI_TIMEOUT_SECONDS`
- `OCR_ENABLED`
- `ENABLE_LARGE_CONTENT_REFINEMENT`
- `OUTPUT_DIR`
- `FRONTEND_DIST_DIR`

No secret values are included here.
