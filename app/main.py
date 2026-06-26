from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging import logger
from app.api import (
    import_router,
    query_router,
    risk_router,
    categorize_router,
    report_router
)

# Initialize FastAPI App
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AI-powered IT Asset Management System skeleton (Clean Architecture)",
    version="1.0.0",
    openapi_url="/api/v1/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API Routers
app.include_router(import_router.router, prefix="/api/v1")
app.include_router(query_router.router, prefix="/api/v1")
app.include_router(risk_router.router, prefix="/api/v1")
app.include_router(categorize_router.router, prefix="/api/v1")
app.include_router(report_router.router, prefix="/api/v1")


@app.get("/", tags=["Health Check"])
def read_root() -> dict:
    """
    Root endpoint serving basic system metadata and verifying application state.
    """
    logger.info("Health check endpoint accessed")
    return {
        "project": settings.PROJECT_NAME,
        "environment": settings.ENV,
        "status": "online",
        "api_docs": "/docs"
    }
