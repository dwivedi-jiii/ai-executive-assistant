import sys
import os
from sqlalchemy import create_engine, text

# Add the project root to the python import path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.config import settings
from app.core.logger import logger

def reset_database():
    """
    Cleans up any partially-applied database schemas and drops the alembic tracker.
    This lets us run a clean, correct migration from scratch.
    """
    logger.info("Connecting to PostgreSQL to clean up tables...")
    engine = create_engine(settings.DATABASE_URL)
    
    # Drops all tables to ensure a clean state
    queries = [
        "DROP TABLE IF EXISTS alembic_version CASCADE;",
        "DROP TABLE IF EXISTS google_credentials CASCADE;",
        "DROP TABLE IF EXISTS emails CASCADE;",
        "DROP TABLE IF EXISTS users CASCADE;"
    ]
    
    with engine.connect() as conn:
        for query in queries:
            conn.execute(text(query))
        conn.commit()
    logger.info("All tables dropped successfully. Database is clean!")

if __name__ == "__main__":
    reset_database()
