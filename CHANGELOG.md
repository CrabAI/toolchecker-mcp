# Changelog

All notable changes to the ToolChecker MCP Server project will be documented in this file.

## [0.1.1] - 2026-01-18

### Fixed
- **MockService Method Signatures**: Changed all MockService methods (`extract`, `sources`, `report`, and `_generate_markdown`) from instance methods to static methods using `@staticmethod` decorator
- **MockService Method Calls**: Updated all tool handlers in main.py to pass `request_id` parameter when calling MockService methods
  - `handle_tc_extract`: Now calls `MockService.extract(input_data, request_id)`
  - `handle_tc_sources`: Now calls `MockService.sources(input_data, request_id)`
  - `handle_tc_report`: Now calls `MockService.report(input_data, request_id)`
- **source_policy Enum**: Added "comprehensive" as a valid value to the `source_policy` field in `TCSourcesInput` schema
  - Updated schemas.py: `Literal["official_first", "balanced", "comprehensive"]`
  - Updated tools/list schema in main.py to match

### Technical Details
**Previous Error:**
```
extract() missing 2 required positional arguments: 'input_data' and 'request_id'
sources() missing 2 required positional arguments: 'input_data' and 'request_id'
source_policy validation error: Input should be 'official_first' or 'balanced' [input_value='comprehensive']
```

**Root Cause:**
- MockService methods were declared as instance methods (with `self`) but called as static methods
- ChatGPT was sending "comprehensive" as source_policy but schema only allowed "official_first" or "balanced"

**Solution:**
- Added `@staticmethod` decorator to all MockService methods
- Removed `self` parameter from method signatures
- Updated method calls to pass both `input_data` and `request_id` parameters
- Updated `self._generate_markdown()` to `MockService._generate_markdown()`
- Added "comprehensive" to source_policy enum

### Testing
Verified all three tools work correctly:
- ✅ tc_extract: Successfully returns comparison specification
- ✅ tc_sources: Successfully returns sources with "comprehensive" policy
- ✅ tc_report: Successfully generates full markdown report

## [0.1.0] - 2026-01-17

### Added
- Initial release with ChatGPT Developer Mode integration
- Complete MCP (Model Context Protocol) implementation
- SSE (Server-Sent Events) endpoint with immediate event emission
- JSON-RPC 2.0 protocol support
- Three tools: tc_extract, tc_sources, tc_report
- Mock mode for development without Core API
- Full Pydantic validation
- Comprehensive logging with request IDs

### Fixed
- Python 3.9 compatibility (changed `str | None` to `Optional[str]`)
- tc_report schema: Added `items` field to sources array parameter
- SSE timeout: Implemented immediate event emission and 15-second ping intervals
- uvicorn proxy headers for ngrok compatibility

### Documentation
- README.md with complete setup instructions
- CHATGPT_INTEGRATION.md with ChatGPT Developer Mode guide
- MCP_PROTOCOL.md with technical protocol details

---

**Version Format:** [MAJOR.MINOR.PATCH]
- MAJOR: Breaking API changes
- MINOR: New features, backward compatible
- PATCH: Bug fixes, backward compatible
