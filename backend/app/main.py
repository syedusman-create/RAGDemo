import os
import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from app.routers import health, chat

app = FastAPI(
    title="Enterprise Knowledge & Analytics Copilot",
    description="FastAPI Backend for Enterprise Copilot",
    version="1.0.0"
)

# CORS middleware configuration
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://rag-demo-ivory.vercel.app",
    "https://rag-demo-kip2vshe8-syed12.vercel.app",
    "https://rag-demo-kip2vshe8-syed12.vercel.app/",
]

# Allow additional origins from environment variable (comma-separated list)
allowed_origins_env = os.getenv("ALLOWED_ORIGINS")
if allowed_origins_env:
    origins.extend([o.strip() for o in allowed_origins_env.split(",") if o.strip()])

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom middleware to calculate and record request execution time (in milliseconds)
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time_ms = (time.time() - start_time) * 1000
    response.headers["X-Process-Time-Ms"] = f"{process_time_ms:.2f}"
    return response

# Include routers
app.include_router(health.router, prefix="/api")
app.include_router(chat.router, prefix="/api")

@app.get("/")
async def root():
    return {
        "message": "Welcome to the Enterprise Knowledge & Analytics Copilot API",
        "documentation": "/docs"
    }
