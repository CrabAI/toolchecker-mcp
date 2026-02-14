import uuid
from contextvars import ContextVar

# Context variable to store request ID across async calls
request_id_var: ContextVar[str] = ContextVar('request_id', default='N/A')


def generate_request_id() -> str:
    """Generate a unique request ID."""
    return f"tc_{uuid.uuid4().hex[:16]}"


def set_request_id(request_id: str):
    """Set the current request ID in context."""
    request_id_var.set(request_id)


def get_request_id() -> str:
    """Get the current request ID from context."""
    return request_id_var.get()
