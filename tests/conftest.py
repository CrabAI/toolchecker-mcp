import pytest
import os


@pytest.fixture(scope="session", autouse=True)
def setup_test_env():
    """Setup test environment variables."""
    os.environ["MOCK_MODE"] = "true"
    os.environ["LOG_LEVEL"] = "DEBUG"
    os.environ["CORE_API_KEY"] = "test_key"
    os.environ["CORE_API_BASE_URL"] = "https://test.example.com"
