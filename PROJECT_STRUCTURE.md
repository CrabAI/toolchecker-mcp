# ToolChecker MCP Server - Project Structure

## Overview

This document provides a comprehensive overview of the ToolChecker MCP Server project structure, architecture decisions, and implementation details.

## Directory Structure

```
toolchecker-mcp/
│
├── app/                          # Main application package
│   ├── __init__.py              # Package initialization
│   ├── main.py                  # FastAPI app, MCP endpoint, tool handlers
│   ├── config.py                # Settings management with Pydantic
│   │
│   ├── models/                  # Data models and schemas
│   │   ├── __init__.py
│   │   └── schemas.py           # Pydantic models for all tools and MCP protocol
│   │
│   ├── services/                # Business logic and external integrations
│   │   ├── __init__.py
│   │   ├── core_api_client.py  # HTTP client for Core API with retry logic
│   │   └── mock_service.py     # Mock implementation for development
│   │
│   └── utils/                   # Utility functions
│       ├── __init__.py
│       ├── logger.py            # Logging configuration and helpers
│       └── request_id.py        # Request ID generation and context management
│
├── tests/                       # Test suite
│   ├── __init__.py
│   ├── conftest.py              # Pytest configuration and fixtures
│   ├── test_mock_service.py    # Tests for mock service
│   └── test_api.py              # Tests for API endpoints
│
├── .env.example                 # Example environment configuration
├── .gitignore                   # Git ignore patterns
├── pytest.ini                   # Pytest configuration
├── requirements.txt             # Python dependencies
│
├── run.sh                       # Unix/Linux/Mac run script
├── run.bat                      # Windows run script
├── test.sh                      # Unix test runner script
│
├── README.md                    # Main documentation
├── DEPLOYMENT_GUIDE.md          # Deployment and Apps SDK submission guide
└── PROJECT_STRUCTURE.md         # This file
```

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      ChatGPT / MCP Host                      │
└───────────────────────────┬─────────────────────────────────┘
                            │ HTTPS POST /mcp
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Application                       │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  MCP Endpoint (/mcp)                                  │  │
│  │  - Request validation                                  │  │
│  │  - Request ID generation                              │  │
│  │  - Tool routing                                        │  │
│  │  - Error handling                                      │  │
│  └────────┬──────────────┬──────────────┬─────────────────┘  │
│           │              │              │                    │
│      tc_extract     tc_sources     tc_report                │
│           │              │              │                    │
│  ┌────────▼──────────────▼──────────────▼─────────────────┐  │
│  │         Service Layer (Conditional)                    │  │
│  │  ┌──────────────┐      ┌──────────────┐               │  │
│  │  │ Mock Service │  OR  │ Core API     │               │  │
│  │  │ (Dev Mode)   │      │ Client       │               │  │
│  │  └──────────────┘      └──────┬───────┘               │  │
│  └──────────────────────────────────┼─────────────────────┘  │
└──────────────────────────────────────┼─────────────────────┘
                                       │ HTTP with retry logic
                                       ▼
                        ┌───────────────────────────┐
                        │   ToolChecker Core API    │
                        │   /extract                │
                        │   /sources                │
                        │   /report                 │
                        └───────────────────────────┘
```

### Request Flow

1. **Incoming Request:**
   - MCP host (ChatGPT) sends POST to `/mcp`
   - Request body contains tool name and arguments

2. **Request Processing:**
   - Generate unique request ID
   - Validate request schema (Pydantic)
   - Route to appropriate tool handler

3. **Service Layer:**
   - Check `MOCK_MODE` setting
   - If true: Use `MockService` (returns dummy data)
   - If false: Use `CoreAPIClient` (calls real API)

4. **Core API Communication (Production):**
   - Add authentication headers
   - Set timeout
   - Make HTTP request
   - Retry on 429/5xx with exponential backoff
   - Parse and validate response

5. **Response:**
   - Format as MCP response
   - Include request ID
   - Return to MCP host

### Error Handling Flow

```
Request Error (4xx)
    ↓
Return immediately with error response

Transient Error (429/5xx/timeout)
    ↓
Retry with exponential backoff
    ↓
Max retries exceeded?
    Yes → Return error response
    No → Retry request

Validation Error
    ↓
Return 422 with validation details

Unexpected Error
    ↓
Log full traceback
    ↓
Return generic error with debug code
```

## Key Components

### 1. Main Application (main.py)

**Responsibilities:**
- FastAPI app initialization
- MCP endpoint implementation
- Tool routing logic
- Error handling middleware
- CORS configuration

**Key Functions:**
- `mcp_endpoint()`: Main entry point for MCP requests
- `handle_tc_extract()`: Extract tool handler
- `handle_tc_sources()`: Sources tool handler
- `handle_tc_report()`: Report tool handler

### 2. Configuration (config.py)

**Responsibilities:**
- Load environment variables
- Provide typed settings
- Default value management

**Key Settings:**
- `mock_mode`: Toggle between mock and real API
- `core_api_base_url`: Core API base URL
- `core_api_key`: Authentication key
- `request_timeout`: HTTP timeout
- `max_retries`: Retry attempts

### 3. Models (models/schemas.py)

**Responsibilities:**
- Define all data structures
- Input/output validation
- Type safety

**Key Models:**
- `TCExtractInput/Output`: Extract tool schemas
- `TCSourcesInput/Output`: Sources tool schemas
- `TCReportInput/Output`: Report tool schemas
- `MCPRequest/Response`: MCP protocol schemas

### 4. Core API Client (services/core_api_client.py)

**Responsibilities:**
- HTTP communication with Core API
- Authentication
- Retry logic with exponential backoff
- Error handling and classification

**Key Features:**
- Automatic retry on 429 (rate limit)
- Automatic retry on 5xx (server error)
- Timeout handling
- Request/response logging

**Retry Strategy:**
```
Attempt 1: Immediate
Attempt 2: Wait 2s (2^1 * 1s backoff)
Attempt 3: Wait 4s (2^2 * 1s backoff)
Max: 3 attempts total
```

### 5. Mock Service (services/mock_service.py)

**Responsibilities:**
- Provide realistic dummy data
- Enable development without Core API
- Simulate API behavior

**Key Features:**
- Query parsing to extract tool names
- Generate realistic sources
- Create formatted markdown reports
- Match production response schemas exactly

### 6. Utilities

#### logger.py
- Structured logging
- Request ID injection
- Sensitive data masking
- Log level configuration

#### request_id.py
- Generate unique IDs (format: `tc_{16-char-hex}`)
- Context variable management for async
- Request tracing across service calls

## Data Flow Examples

### Example 1: tc_extract Flow

**Input:**
```json
{
  "tool": "tc_extract",
  "arguments": {
    "query": "Compare ChatGPT and Claude for content writing",
    "context": {
      "use_case": "tool_comparison",
      "output_format": "notion_1page"
    }
  }
}
```

**Processing:**
1. Validate with `TCExtractInput` schema
2. Mask sensitive parts of query in logs
3. Call mock/real service
4. Parse response with `TCExtractOutput` schema

**Output:**
```json
{
  "success": true,
  "data": {
    "comparison_spec": {
      "tools": ["ChatGPT", "Claude"],
      "decision_criteria": [...],
      "followup_questions": [...],
      "assumptions": [...]
    }
  },
  "request_id": "tc_abc123...",
  "error": null,
  "debug_code": null
}
```

### Example 2: Error Handling

**Scenario:** Core API returns 429 (rate limited)

**Flow:**
1. First attempt fails with 429
2. Log warning: "Rate limited by Core API (429), will retry"
3. Wait 2 seconds (backoff)
4. Retry request
5. If successful: return response
6. If still failing after max retries: return error with debug code

## Testing Strategy

### Unit Tests

**test_mock_service.py:**
- Test extract returns valid schema
- Test sources returns valid sources array
- Test report generates markdown
- Test schema validation

**test_api.py:**
- Test health endpoints
- Test MCP endpoint with valid input
- Test error handling with invalid input
- Test tool routing

### Test Coverage Goals

- Unit tests: >80% coverage
- Integration tests: Critical paths
- Mock mode: 100% functionality parity

### Running Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=app --cov-report=html

# Specific file
pytest tests/test_mock_service.py -v

# Specific test
pytest tests/test_mock_service.py::test_mock_extract_returns_valid_output -v
```

## Configuration Management

### Environment Variables Priority

1. System environment variables (highest priority)
2. `.env` file
3. Default values in `config.py` (lowest priority)

### Development vs Production

**Development (.env):**
```env
MOCK_MODE=true
LOG_LEVEL=DEBUG
```

**Production (.env):**
```env
MOCK_MODE=false
CORE_API_BASE_URL=https://api.toolchecker.com
CORE_API_KEY=<real-key>
LOG_LEVEL=INFO
REQUEST_TIMEOUT=30
MAX_RETRIES=2
```

## Security Considerations

### Implemented

1. **Input Validation:** Pydantic schemas validate all inputs
2. **Sensitive Data Masking:** Query strings truncated in logs
3. **Timeouts:** Prevent hanging requests
4. **Rate Limiting:** Handled via retry logic
5. **HTTPS:** Enforced in production
6. **Secrets Management:** API keys in environment variables

### Additional Recommendations

1. Add authentication for admin endpoints
2. Implement rate limiting per client
3. Add request signing for Core API calls
4. Set up WAF (Web Application Firewall)
5. Regular security audits
6. Dependency vulnerability scanning

## Performance Optimization

### Current Implementation

- Async/await for non-blocking I/O
- Connection pooling (httpx)
- Fast JSON parsing (Pydantic)
- Minimal dependencies

### Scalability Considerations

**Horizontal Scaling:**
- Stateless design (scales easily)
- No shared state between requests
- Load balancer compatible

**Vertical Scaling:**
- Increase workers: `--workers N`
- Use production ASGI server: uvicorn with uvloop

**Caching Opportunities:**
- Common comparison specs
- Frequently accessed sources
- Report templates

## Monitoring and Observability

### Logging

**Log Levels:**
- DEBUG: Detailed flow information
- INFO: Request/response tracking
- WARNING: Retries, rate limits
- ERROR: Failures, exceptions

**Log Format:**
```
2026-01-17 10:30:45 [INFO] [app.main] [tc_abc123] Processing tool: tc_extract
```

### Metrics to Track

- Request rate (req/sec)
- Response time (p50, p95, p99)
- Error rate (%)
- Core API latency
- Retry rate
- Success/failure ratio per tool

### Alerting Thresholds

- Error rate > 5%
- Response time p95 > 5s
- Uptime < 99.9%
- Core API failures > 10/min

## Future Enhancements

### Planned Features

1. **Caching Layer:**
   - Redis integration
   - TTL-based cache invalidation
   - Cache hit rate tracking

2. **Advanced Analytics:**
   - Tool usage statistics
   - Popular comparison queries
   - User behavior patterns

3. **Enhanced Reporting:**
   - Multiple output formats
   - Custom templates
   - Export to various formats (PDF, DOCX)

4. **API Versioning:**
   - Support multiple API versions
   - Backward compatibility
   - Deprecation strategy

5. **WebSocket Support:**
   - Real-time progress updates
   - Streaming responses
   - Long-running operations

### Technical Debt

- Add integration tests with real Core API (staging)
- Implement circuit breaker pattern
- Add request queuing for rate limiting
- Enhance error messages with suggested fixes
- Add API documentation with OpenAPI/Swagger

## Development Workflow

### Setup

```bash
git clone <repo>
cd toolchecker-mcp
./run.sh  # Creates venv, installs deps, starts server
```

### Making Changes

1. Create feature branch
2. Make changes
3. Run tests: `./test.sh`
4. Commit with descriptive message
5. Create pull request

### Code Style

- Follow PEP 8
- Use type hints
- Write docstrings for public functions
- Keep functions focused and small
- Comment complex logic

## Troubleshooting Guide

### Common Issues

**Issue:** Server won't start
- **Solution:** Check Python version (3.9+), verify dependencies installed

**Issue:** Tests failing
- **Solution:** Ensure `MOCK_MODE=true` in test environment

**Issue:** Core API timeout
- **Solution:** Increase `REQUEST_TIMEOUT`, check network connectivity

**Issue:** 422 Validation Error
- **Solution:** Check request payload against schema in models/schemas.py

### Debug Mode

Enable verbose logging:
```bash
export LOG_LEVEL=DEBUG
python -m app.main
```

## Contributing

### Guidelines

1. Write tests for new features
2. Update documentation
3. Follow existing code patterns
4. Add type hints
5. Keep commits atomic

### Pull Request Checklist

- [ ] Tests pass
- [ ] Documentation updated
- [ ] Type hints added
- [ ] No security vulnerabilities
- [ ] Changelog updated

## License

MIT License - See LICENSE file for details

## Support

- **Documentation:** README.md, this file
- **Issues:** GitHub Issues
- **Email:** support@yourdomain.com

---

**Last Updated:** 2026-01-17
**Version:** 1.0
**Maintainer:** ToolChecker Team
