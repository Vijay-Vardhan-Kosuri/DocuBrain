# DocuBrain — AI Document Intelligence Platform

DocuBrain is a full-stack, multi-tenant AI document intelligence platform built with **Django + Django REST Framework + Celery + Channels** on the backend and **React + TypeScript + Vite + Tailwind CSS + TanStack Query + Zustand** on the frontend.

## Key Features

- **Authentication & Security**: Email verification, JWT login with refresh token rotation & blacklisting, TOTP Multi-Factor Authentication (MFA), password reset, active session management, and login history.
- **Role-Based Access Control (RBAC)**: 8 system roles (`Super Admin`, `Organization Admin`, `Workspace Manager`, `Document Manager`, `AI Analyst`, `Standard User`, `Viewer`, `Auditor`), custom roles, permission inheritance, and strict API + document-level enforcement.
- **Multi-Organization & Workspace Isolation**: Tenant-isolated organizations, workspaces, invitations, duplicate policies, and usage statistics.
- **Document Upload & 14-Stage Processing Pipeline**: Supports PDF, DOCX, DOC, TXT, CSV, XLSX, XLS, and PPTX with single/batch upload, SHA-256 deduplication, versioning, OCR fallback, table detection, chunking, and vector indexing.
- **AI Document Q&A (RAG) & Chat Workspace**: Provider-independent AI engine (OpenAI, Anthropic, Gemini, Ollama, Custom, plus grounded extractive local mode), validated page-level citations, prompt-injection defense, and conversation history.
- **Summarization & Structured Extraction**: 12 summarization modes (including hierarchical long-document summarization) and table/entity/custom-field extraction with CSV, XLSX, and JSON export.
- **Collaboration, Notifications, Analytics & Audit**: Document sharing with view/edit/revoke, comments, annotations, real-time notifications, live DB analytics, and immutable audit logs.

## Local Development Setup (Windows / macOS / Linux)

### 1. Environment Configuration
```bash
cp .env.example .env
```

### 2. Backend Setup & Run
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate

pip install -r requirements-dev.txt
python manage.py migrate
python manage.py seed_rbac
python manage.py runserver 0.0.0.0:8000
```

### 3. Optional Background Worker (when using Redis)
```bash
cd backend
celery -A config worker -l info
```

### 4. Frontend Setup & Run
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser. API documentation (Swagger UI) is available at **http://localhost:8000/api/docs/**.

## Running Tests

### Backend (Pytest)
```bash
cd backend
pytest
```

### Frontend (Vitest + React Testing Library)
```bash
cd frontend
npm test
```

## Docker Compose Deployment
```bash
docker compose up --build -d
```

## CI/CD
GitHub Actions workflows are configured under `.github/workflows/` (`ci.yml`, `backend-tests.yml`, `frontend-tests.yml`, `code-quality.yml`, `security-scan.yml`, `dependency-check.yml`).
