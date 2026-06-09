# app/db/database.py

from sqlalchemy import create_engine, MetaData, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import sessionmaker, declarative_base, DeclarativeBase
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Database configuration
if settings.DATABASE_URL.startswith("sqlite"):
    # SQLite configuration
    DATABASE_URL = settings.DATABASE_URL
    ASYNC_DATABASE_URL = settings.DATABASE_URL.replace("sqlite:///", "sqlite+aiosqlite:///")
    engine_kwargs = {
        "echo": settings.LOG_LEVEL == "DEBUG",
        "connect_args": {"check_same_thread": False}
    }
    async_engine_kwargs = {
        "echo": settings.LOG_LEVEL == "DEBUG",
        "connect_args": {"check_same_thread": False}
    }
else:
    # PostgreSQL configuration
    DATABASE_URL = settings.DATABASE_URL
    ASYNC_DATABASE_URL = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
    engine_kwargs = {
        "echo": settings.LOG_LEVEL == "DEBUG",
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
        "pool_pre_ping": True,
        "pool_recycle": 3600
    }
    async_engine_kwargs = {
        "echo": settings.LOG_LEVEL == "DEBUG",
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
        "pool_pre_ping": True,
        "pool_recycle": 3600
    }

# Sync engine (for migrations and admin tasks)
engine = create_engine(DATABASE_URL, **engine_kwargs)

# Async engine (for application operations)
async_engine = create_async_engine(ASYNC_DATABASE_URL, **async_engine_kwargs)

# Session factories
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
AsyncSessionLocal = async_sessionmaker(
    async_engine, 
    class_=AsyncSession, 
    expire_on_commit=False
)

# Base model
class Base(DeclarativeBase):
    pass

# Database dependency for sync operations
def get_db():
    """Get database session for sync operations"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Database dependency for async operations
async def get_async_db():
    """Get database session for async operations"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

async def init_db():
    """Initialize database tables"""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_apply_sqlite_compat_migrations)
    logger.info("Database initialized successfully")


def _apply_sqlite_compat_migrations(connection):
    """Patch older SQLite dev databases that predate current models.

    SQLAlchemy `create_all()` creates missing tables, but it does not add
    columns to tables that already exist. This keeps local/demo SQLite DBs
    usable without forcing users to delete their data.
    """
    if connection.dialect.name != "sqlite":
        return

    existing_tables = {
        row[0] for row in connection.execute(
            text("SELECT name FROM sqlite_master WHERE type='table'")
        )
    }
    if "replay_executions" not in existing_tables:
        return

    replay_columns = {
        row[1] for row in connection.execute(text("PRAGMA table_info(replay_executions)"))
    }
    if "replay_trace_id" not in replay_columns:
        connection.execute(text("ALTER TABLE replay_executions ADD COLUMN replay_trace_id VARCHAR(255)"))
        connection.execute(
            text(
                "UPDATE replay_executions "
                "SET replay_trace_id = trace_id || '-replay-' || id "
                "WHERE replay_trace_id IS NULL OR replay_trace_id = ''"
            )
        )

    existing_indexes = {
        row[1] for row in connection.execute(text("PRAGMA index_list(replay_executions)"))
    }
    if "ix_replay_executions_replay_trace_id" not in existing_indexes:
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_replay_executions_replay_trace_id "
                "ON replay_executions (replay_trace_id)"
            )
        )

async def close_db():
    """Close database connections"""
    await async_engine.dispose()
    logger.info("Database connections closed")
