# backend/app/main.py
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.core.logging import setup_logging
from app.core.config import settings
from app.schemas.common import APIResponse, HealthResponse
from app.core.errors import (
    http_exception_handler,
    validation_exception_handler,
    generic_exception_handler
)
from app.api.v1.auth import router as auth_router
from app.api.v1 import keys
from app.api.v1.satellite import router as satellite_router
from app.core.rate_limit import get_limiter
from fastapi import HTTPException, status

setup_logging()

app = FastAPI(
    title="CarbonSphere AI",
    description="Multi-Agent AI platform for carbon credit markets with Knowledge Brain",
    version="0.5.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Setup rate limiting
limiter = get_limiter()
app.state.limiter = limiter

@app.exception_handler(RateLimitExceeded)
async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """Handle rate limit exceeded errors."""
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Rate limit exceeded"
    )

# Register error handlers
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(status="healthy", version="0.5.0")

@app.get("/api/v1/", response_model=APIResponse[dict])
async def root() -> APIResponse[dict]:
    """API root with info."""
    return APIResponse[dict](
        data={"message": "CarbonSphere AI API", "docs": "/docs"},
        meta={"version": "0.5.0"}
    )

# Register v1 routers
app.include_router(auth_router, prefix="/api/v1")
app.include_router(keys.router, prefix="/api/v1")
app.include_router(satellite_router, prefix="/api/v1")
from app.api.v1 import projects, settings, agents, knowledge, mrv, portfolio, compliance
app.include_router(projects.router, prefix="/api/v1")
app.include_router(settings.router, prefix="/api/v1")
app.include_router(agents.router, prefix="/api/v1")
app.include_router(knowledge.router, prefix="/api/v1/knowledge")
app.include_router(mrv.router, prefix="/api/v1/mrv")
app.include_router(portfolio.router, prefix="/api/v1/portfolio")
app.include_router(compliance.router, prefix="/api/v1/compliance")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings["server"]["host"],
        port=settings["server"]["port"],
        reload=True
    )
