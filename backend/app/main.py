import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from app.routers import health, chat

app = FastAPI(
    title="Enterprise Knowledge & Analytics Copilot",
    description="FastAPI Backend for Enterprise Copilot",
    version="1.0.0"
)

# CORS middleware configuration specifically for frontend local development server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173","https://rag-demo-ivory.vercel.app/"],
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
