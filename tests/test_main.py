from fastapi.testclient import TestClient

def test_read_root(client: TestClient) -> None:
    """
    Tests that the root endpoint (GET /) serves the HTML frontend dashboard.
    """
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "AI Executive Assistant Dashboard" in response.text



def test_health_check(client: TestClient) -> None:
    """
    Tests that the health check endpoint (GET /health) returns status 200 or 503
    depending on the database connection state.
    """
    response = client.get("/health")
    # If database is connected, it should return 200. 
    # If not connected yet, it might return 503.
    # In both cases, the response must have a JSON payload containing the database state.
    assert response.status_code in [200, 503]
    data = response.json()
    if response.status_code == 200:
        assert data["status"] == "healthy"
        assert data["database"] == "connected"
    else:
        assert "detail" in data
