import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.database import engine
from app.models.base import Base


@pytest.fixture(scope="module")
def client() -> TestClient:
    """
    Returns a FastAPI test client instance.
    Drops and recreates all database tables to ensure test isolation.
    """
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    with TestClient(app) as c:
        yield c
