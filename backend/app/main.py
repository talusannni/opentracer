# app/main.py

from fastapi import FastAPI, Request, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager

from app.api.auth import router as auth_router
from app.api.trace import router as trace_router
from app.api.cache import router as cache_router
from app.api.replay import router as replay_router
from app.api.monitoring import router as monitoring_router
from app.api.search import router as search_router
from app.db.database import init_db, close_db, AsyncSessionLocal
from app.core.config import settings
from app.core.middleware import RequestLoggingMiddleware, SecurityHeadersMiddleware
from app.core.logging import logger
from app.core.exceptions import CortexTraceException
from app.core.cache import cache
from app.core.plugin_loader import load_plugins
from app.core.rate_limiting import limiter, rate_limit_exceeded_handler, RateLimitExceeded
from sqlalchemy import text

# Templates instance
from app.core.ui_registry import (
    REGISTERED_NAV_ITEMS
)

templates = Jinja2Templates(
    directory="app/templates"
)


templates.env.globals["nav_items"] = (
    REGISTERED_NAV_ITEMS
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting CortexTrace application...")

    load_plugins()

    await init_db()
    logger.info("Database initialized successfully")
    
    # Initialize cache
    await cache.connect()
    logger.info("Cache service initialized")
    
    yield
    
    # Shutdown
    logger.info("Shutting down CortexTrace application...")
    await cache.disconnect()
    await close_db()
    logger.info("Application shutdown complete")


# Create FastAPI application with enhanced configuration
app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.DESCRIPTION,
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
    contact={
        "name": "CortexTrace",
        "url": "https://github.com/talusannni/opentracer/issues"
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT"
    }
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add custom middleware
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestLoggingMiddleware)

# Add monitoring middleware
from app.monitoring.metrics import metrics_middleware
app.middleware("http")(metrics_middleware)

# Add rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# Register API routes
app.include_router(
    auth_router,
    prefix="/api/v1/auth",
    tags=["Authentication"]
)

app.include_router(
    trace_router,
    prefix="/api/v1",
    tags=["Traces"]
)

app.include_router(
    cache_router,
    prefix="/api/v1/cache",
    tags=["Cache"]
)

app.include_router(
    replay_router,
    prefix="/api/v1",
    tags=["Replay"]
)

app.include_router(
    monitoring_router,
    prefix="/api/v1/monitoring",
    tags=["Monitoring"]
)
app.include_router(
    search_router,
    prefix="/api/v1",
    tags=["Search"]
)

@app.get("/")
async def root():
    return RedirectResponse(url="/ui")


async def app_builder(request: Request):
    """Render the app builder"""
    try:
        return templates.TemplateResponse(
            "app_builder_correct.html", 
            {"request": request}
        )
    except Exception as e:
        logger.error(f"Failed to render app builder: {str(e)}")
        return HTMLResponse(
            content="<h1>Error</h1><p>Failed to load app builder.</p>",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@app.get(
    "/login",
    response_class=HTMLResponse,
    summary="Login page",
    description="Render the login page for UI authentication.",
    tags=["UI"],
    responses={
        200: {"description": "Login page rendered successfully"}
    }
)
async def login_page(request: Request):
    """Render the login page"""
    try:
        return templates.TemplateResponse(
            "login.html", 
            {"request": request}
        )
    except Exception as e:
        logger.error(f"Failed to render login page: {str(e)}")
        return HTMLResponse(
            content="<h1>Error</h1><p>Failed to load login page.</p>",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@app.get(
    "/trace/detail",
    response_class=HTMLResponse,
    summary="Trace detail view",
    description="Render the detailed trace view with timeline and metrics.",
    tags=["UI"],
    responses={
        200: {"description": "Trace detail view rendered successfully"}
    }
)
async def trace_detail_page(request: Request):
    """Render the trace detail page"""
    try:
        return templates.TemplateResponse(
            "trace_detail_modern.html", 
            {"request": request}
        )
    except Exception as e:
        logger.error(f"Failed to render trace detail page: {str(e)}")
        return HTMLResponse(
            content="<h1>Error</h1><p>Failed to load trace detail page.</p>",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@app.get(
    "/replay",
    response_class=HTMLResponse,
    summary="Replay interface",
    description="Render the trace replay interface for re-executing traces.",
    tags=["UI"],
    responses={
        200: {"description": "Replay interface rendered successfully"}
    }
)
async def replay_page(request: Request):
    """Render the replay page"""
    try:
        return templates.TemplateResponse(
            "replay_v2.html", 
            {"request": request}
        )
    except Exception as e:
        logger.error(f"Failed to render replay page: {str(e)}")
        return HTMLResponse(
            content="<h1>Error</h1><p>Failed to load replay page.</p>",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@app.get(
    "/ui",
    response_class=HTMLResponse,
    summary="UI entrypoint",
    description="Redirect to the CortexTrace dashboard.",
    tags=["UI"]
)
async def ui_redirect(request: Request):
    """Redirect /ui to the dashboard"""
    return RedirectResponse(url="/dashboard")


@app.get(
    "/ui/{trace_id}",
    response_class=HTMLResponse,
    summary="Trace detail page",
    description="Render the trace detail UI for a specific trace.",
    tags=["UI"]
)
async def ui_trace_detail(request: Request, trace_id: str):
    """Render a trace detail page for a given trace ID"""
    try:
        return templates.TemplateResponse(
            "trace_ui.html",
            {"request": request, "trace_id": trace_id}
        )
    except Exception as e:
        logger.error(f"Failed to render trace UI: {str(e)}")
        return HTMLResponse(
            content="<h1>Error</h1><p>Failed to load trace visualization.</p>",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@app.get(
    "/dashboard",
    response_class=HTMLResponse,
    summary="Dashboard",
    description="Render the main CortexTrace dashboard with trace overview and statistics.",
    tags=["UI"],
    responses={
        200: {"description": "Dashboard rendered successfully"}
    }
)
async def dashboard_page(request: Request):
    """Render the dashboard"""
    try:
        return templates.TemplateResponse(
            "dashboard.html", 
            {"request": request}
        )
    except Exception as e:
        logger.error(f"Failed to render dashboard: {str(e)}")
        return HTMLResponse(
            content="<h1>Error</h1><p>Failed to load dashboard.</p>",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


async def check_db_health() -> bool:
    """Check database connectivity with lightweight query"""
    try:
        async with AsyncSessionLocal() as session:
            # Execute lightweight SELECT 1 query
            result = await session.execute(text("SELECT 1"))
            result.fetchone()
            return True
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        return False


@app.get(
    "/health",
    summary="Health check",
    description="Simple health check endpoint to verify the service is running.",
    tags=["Health"],
    responses={
        200: {
            "description": "Service is healthy",
            "content": {
                "application/json": {
                    "example": {
                        "message": "CortexTrace is running",
                        "version": "1.0.0",
                        "status": "healthy"
                    }
                }
            }
        }
    }
)
async def health_check():
    """Health check endpoint"""
    try:
        # Check database connectivity
        db_healthy = await check_db_health()
        db_status = "connected" if db_healthy else "disconnected"
        
        if not db_healthy:
            return {
                "status": "unhealthy",
                "message": "CortexTrace is running but database is disconnected",
                "version": settings.VERSION,
                "database": db_status,
                "timestamp": "2024-01-01T00:00:00Z"
            }
        
        return {
            "status": "healthy",
            "message": "CortexTrace is running",
            "version": settings.VERSION,
            "database": db_status,
            "timestamp": "2024-01-01T00:00:00Z"
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "version": settings.VERSION,
            "error": str(e),
            "timestamp": "2024-01-01T00:00:00Z"
        }




# Global exception handler
@app.exception_handler(CortexTraceException)
async def cortextrace_exception_handler(request: Request, exc: CortexTraceException):
    """Handle custom CortexTrace exceptions"""
    logger.error(f"CortexTrace exception: {exc.message}", extra=exc.details)
    return {
        "error": type(exc).__name__,
        "message": exc.message,
        "details": exc.details
    }


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    logger.error(f"Unexpected exception: {str(exc)}")
    return {
        "error": "InternalServerError",
        "message": "An unexpected error occurred",
        "request_id": getattr(request.state, "request_id", None)
    }
