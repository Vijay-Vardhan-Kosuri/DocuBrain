# DocuBrain Architecture Overview

- **Backend (`backend/`)**: Modular Django apps (`accounts`, `authentication`, `rbac`, `organizations`, `workspaces`, `storage`, `documents`, `document_processing`, `embeddings`, `ai_engine`, `rag`, `conversations`, `summarization`, `extraction`, `search`, `collaboration`, `notifications`, `analytics`, `audit`, `administration`, `billing`, `integrations`).
- **Frontend (`frontend/`)**: React 18 + TypeScript + Vite SPA with TanStack Query for server state, Zustand for auth/toast state, React Hook Form + Zod for validated forms, and Recharts for analytics.
- **Storage & Vector Layer**: Pluggable local filesystem or S3-compatible object storage; local cosine vector index or Qdrant.
