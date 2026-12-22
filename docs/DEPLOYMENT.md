# Deployment Guide

1. Copy `.env.example` to `.env` and set `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS`, and database/Redis credentials.
2. Configure `AI_PROVIDER` and `AI_API_KEY` for live LLM inference, or leave blank to use grounded local extractive mode.
3. Run `docker compose up --build -d` to start MySQL 8, Redis, Qdrant, Django/Daphne ASGI backend, Celery worker, and Nginx-served frontend.
