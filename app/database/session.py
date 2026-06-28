from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings
from app.core.logger import logger

# 1. Create the SQLAlchemy Database Engine
# we disable pool_pre_ping to check connection health on checkouts automatically.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    # SQLALchemy connection pool configuration
    pool_size=10,
    max_overflow=20
)

# 2. Create the SessionLocal class (a session factory for transactions)
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# 3. Create the Declarative Base class for ORM models
Base = declarative_base()

def get_db() -> Generator:
    """
    Dependency generator function that yields a database session.
    Ensures that the database session is closed correctly after each request,
    preventing connection leaks. Suitable for FastAPI Depends injection.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error occurred: {str(e)}")
        raise
    finally:
        db.close()
