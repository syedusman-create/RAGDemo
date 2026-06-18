# Enterprise Knowledge & Analytics Copilot

An enterprise-ready AI copilot designed for knowledge retrieval, SQL analytics, explainability, and context-aware chat.

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── chat.py
│   │   │   └── health.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── router_service.py
│   │   │   ├── sql_service.py
│   │   │   ├── rag_service.py
│   │   │   ├── memory_service.py
│   │   │   └── explainability_service.py
│   │   └── models/
│   │       ├── __init__.py
│   │       └── schemas.py
│   ├── scripts/
│   │   ├── load_adventureworks.py
│   │   └── ingest_handbook.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ChatInterface.tsx
│   │   │   ├── ExplainabilityPanel.tsx
│   │   │   ├── MessageBubble.tsx
│   │   │   └── VisualizationCard.tsx
│   │   ├── hooks/
│   │   │   └── useChat.ts
│   │   ├── types/
│   │   │   └── index.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── public/
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.ts
│   ├── vite.config.ts
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Setup & Running

To run the application using Docker Compose:

1. Copy `.env.example` to `.env` and fill in the required environment variables:
   ```bash
   cp .env.example .env
   ```
2. Start the services:
   ```bash
   docker-compose up --build
   ```
3. Access the frontend at `http://localhost:5173` and the backend health check at `http://localhost:8000/health`.
