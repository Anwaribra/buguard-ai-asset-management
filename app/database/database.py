from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# Create engine with appropriate connection pooling options for production-ready setups
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,  # checks validity of connection before executing queries
    pool_size=10,         # base size of connection pool
    max_overflow=20,     # max connections above pool_size to spin up during high demand
)

# Local session generator
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)
