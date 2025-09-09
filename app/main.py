"""
Main FastAPI Application for A2A Compliant Agent
"""

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import sys
from datetime import datetime

from app.config import get_settings
from app.routes.agent_card import router as agent_card_router
from app.routes.message import router as message_router


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler("agent.log")],
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    logger.info("Starting A2A Agent application...")
    settings = get_settings()

    if not settings.openai_api_key:
        logger.error("OPENAI_API_KEY is required but not set")
        sys.exit(1)

    logger.info(f"Agent configured with model: {settings.openai_model}")
    logger.info("Using in-memory store for conversation memory")

    yield

    logger.info("Shutting down A2A Agent application...")


app = FastAPI(
    title="A2A Compliant Agent",
    description="Multi-capability agent with A2A protocol support featuring QA, code execution, web browsing, image understanding, hashing, and memory capabilities",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)


ALLOWED_ORIGINS = [
    "https://ape.llm.phd",
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agent_card_router, tags=["Agent Discovery"])
app.include_router(message_router, tags=["Message Processing"])


@app.get("/info", tags=["Health"])
async def root():
    """Root endpoint with basic information"""
    settings = get_settings()
    return {
        "name": "A2A Compliant Agent",
        "version": "1.0.0",
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "capabilities": [
            "qa_and_math",
            "code_execution",
            "web_browsing",
            "image_understanding",
            "hashing_operations",
            "conversational_memory",
        ],
        "endpoints": {
            "agent_card": "/.well-known/agent-card.json",
            "message": "/",
            "docs": "/docs",
        },
        "config": {
            "model": settings.openai_model,
            "vision_model": settings.openai_vision_model,
            "max_message_size": settings.max_message_size,
            "memory_store": "memory",
        },
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check endpoint"""
    settings = get_settings()

    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "components": {
            "api_server": "healthy",
            "openai_config": "healthy" if settings.openai_api_key else "error",
            "memory_store": "healthy",
            "capabilities": "healthy",
        },
        "capabilities": [
            "qa_and_math",
            "code_execution",
            "web_browsing",
            "image_understanding",
            "hashing_operations",
            "conversational_memory",
        ],
    }

    unhealthy_components = [
        k for k, v in health_status["components"].items() if v != "healthy"
    ]
    if unhealthy_components:
        health_status["status"] = "degraded"
        health_status["issues"] = unhealthy_components

    return health_status


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions"""
    logger.error(f"HTTP Exception: {exc.status_code} - {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "jsonrpc": "2.0",
            "error": {"code": exc.status_code, "message": exc.detail},
            "id": None,
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    logger.error(f"Unexpected error: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "jsonrpc": "2.0",
            "error": {"code": -32603, "message": "Internal error", "data": str(exc)},
            "id": None,
        },
    )


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests"""
    start_time = datetime.utcnow()

    response = await call_next(request)

    process_time = (datetime.utcnow() - start_time).total_seconds()
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Time: {process_time:.4f}s"
    )

    return response


if __name__ == "__main__":
    settings = get_settings()

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info",
    )
