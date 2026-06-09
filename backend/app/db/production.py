# app/db/production.py

"""
Production database configuration and utilities
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.core.logging import logger

def create_production_engine():
    """Create database engine with production settings"""
    engine_kwargs = {
        "echo": settings.DEBUG,
        "future": True
    }
    
    # SQLite-specific settings
    if "sqlite" in settings.DATABASE_URL:
        engine_kwargs.update({
            "connect_args": {
                "check_same_thread": False,
                "timeout": 20
            },
            "poolclass": None  # SQLite doesn't support connection pooling
        })
    
    # PostgreSQL-specific settings
    elif "postgresql" in settings.DATABASE_URL:
        engine_kwargs.update({
            "poolclass": QueuePool,
            "pool_size": int(os.getenv("DATABASE_POOL_SIZE", "10")),
            "max_overflow": int(os.getenv("DATABASE_MAX_OVERFLOW", "20")),
            "pool_pre_ping": True,
            "pool_recycle": 3600,  # Recycle connections after 1 hour
            "connect_args": {
                "application_name": "cortextrace",
                "connect_timeout": 10,
                "command_timeout": 30
            }
        })
    
    engine = create_engine(settings.DATABASE_URL, **engine_kwargs)
    logger.info(f"Created database engine for: {settings.DATABASE_URL.split('://')[0]}://")
    
    return engine

def create_production_session_factory():
    """Create session factory with production settings"""
    engine = create_production_engine()
    
    session_factory = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
        future=True
    )
    
    return session_factory

def get_database_health():
    """Check database health and connectivity"""
    try:
        engine = create_production_engine()
        
        with engine.connect() as conn:
            from sqlalchemy import text
            # Test basic connectivity
            result = conn.execute(text("SELECT 1")).fetchone()
            
            if result and result[0] == 1:
                # Get database info
                if "postgresql" in settings.DATABASE_URL:
                    version_result = conn.execute(text("SELECT version()")).fetchone()
                    version = version_result[0] if version_result else "Unknown"
                elif "sqlite" in settings.DATABASE_URL:
                    version_result = conn.execute(text("SELECT sqlite_version()")).fetchone()
                    version = f"SQLite {version_result[0]}" if version_result else "SQLite Unknown"
                else:
                    version = "Unknown database"
                
                return {
                    "status": "healthy",
                    "database": settings.DATABASE_URL.split('://')[0],
                    "version": version,
                    "connection": "successful"
                }
            else:
                return {
                    "status": "unhealthy",
                    "error": "Database query failed"
                }
                
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }

