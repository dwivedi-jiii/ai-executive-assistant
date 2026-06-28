import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture(scope="module")
def client() -> TestClient:
    """
    Provides a synchronous FastAPI TestClient to be used in endpoint tests.
    """
    with TestClient(app) as test_client:
        yield test_client
