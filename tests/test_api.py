import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models import TCExtractInput, ExtractContext


client = TestClient(app)


def test_root_endpoint():
    """Test root endpoint returns status."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "running"
    assert "version" in data


def test_health_endpoint():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


def test_mcp_endpoint_tc_extract():
    """Test MCP endpoint with tc_extract tool."""
    payload = {
        "tool": "tc_extract",
        "arguments": {
            "query": "Compare ChatGPT and Claude",
            "context": {
                "use_case": "tool_comparison",
                "output_format": "notion_1page"
            }
        }
    }

    response = client.post("/mcp", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["success"] is True
    assert "data" in data
    assert "comparison_spec" in data["data"]
    assert "request_id" in data


def test_mcp_endpoint_invalid_tool():
    """Test MCP endpoint with invalid tool name."""
    payload = {
        "tool": "invalid_tool",
        "arguments": {}
    }

    response = client.post("/mcp", json=payload)
    # Pydantic validation error returns 422 or 500
    assert response.status_code in [422, 500]

    # If 422, it's a validation error detail
    # If 500, it should have an error response
    if response.status_code == 500:
        data = response.json()
        assert data["success"] is False
        assert "error" in data


def test_mcp_endpoint_missing_arguments():
    """Test MCP endpoint with missing required arguments."""
    payload = {
        "tool": "tc_extract",
        "arguments": {}  # Missing required 'query' field
    }

    response = client.post("/mcp", json=payload)
    # Should fail validation
    assert response.status_code in [422, 500]
