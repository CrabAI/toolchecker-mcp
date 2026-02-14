from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any, AsyncGenerator
import traceback
import asyncio
import json

from app.config import settings
from app.utils import get_logger, generate_request_id, mask_sensitive_data
from app.utils.request_id import set_request_id
from app.services import CoreAPIClient, MockService
from app.services.core_api_client import CoreAPIError
from app.models import (
    TCExtractInput,
    TCSourcesInput,
    TCReportInput,
    MCPRequest,
    MCPResponse,
    MCPError,
)


logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="ToolChecker MCP Server",
    description="MCP server for AI tool comparison and verification",
    version="0.1.0",
)

# CORS middleware for ChatGPT Developer Mode
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint - provides MCP endpoint information."""
    return {
        "name": "ToolChecker MCP Server",
        "version": "0.1.0",
        "status": "running",
        "mock_mode": settings.mock_mode,
        "mcp_endpoint": "/mcp",
        "endpoints": {
            "sse": "GET /mcp",
            "jsonrpc": "POST /mcp/messages",
            "hybrid": "POST /mcp"
        }
    }


@app.get("/health")
async def health():
    """Detailed health check."""
    return {
        "status": "healthy",
        "mock_mode": settings.mock_mode,
        "core_api_url": settings.core_api_base_url if not settings.mock_mode else "N/A (mock mode)",
    }


# ============================================================================
# MCP Protocol Implementation (SSE + JSON-RPC)
# ============================================================================

async def sse_generator() -> AsyncGenerator[str, None]:
    """
    SSE event generator for MCP protocol.

    Immediately sends initial endpoint event, then sends periodic pings
    every 15 seconds to keep connection alive.
    """
    # Send initial endpoint event immediately
    endpoint_event = {
        "jsonrpc": "2.0",
        "method": "endpoint",
        "params": {
            "uri": "/mcp/messages"
        }
    }
    yield f"event: endpoint\ndata: {json.dumps(endpoint_event)}\n\n"

    # Keep connection alive with periodic pings (every 15 seconds)
    try:
        while True:
            await asyncio.sleep(15)
            yield f"event: ping\ndata: {{}}\n\n"
    except asyncio.CancelledError:
        logger.info("SSE connection closed")
        raise


@app.get("/mcp")
async def mcp_sse_endpoint():
    """
    MCP SSE endpoint for ChatGPT Developer Mode.

    Returns a Server-Sent Events (SSE) stream that:
    1. Immediately sends an endpoint event pointing to /mcp/messages
    2. Sends periodic ping events every 15 seconds to keep connection alive

    This endpoint must be lightweight and return immediately with streaming response.
    """
    logger.info("SSE connection established")

    return StreamingResponse(
        sse_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        }
    )


@app.post("/mcp/messages")
async def mcp_messages_endpoint(request: Request):
    """
    MCP JSON-RPC endpoint for handling tool invocations.

    Supports JSON-RPC 2.0 protocol with methods:
    - initialize: Initialize the MCP session
    - tools/list: List available tools
    - tools/call: Execute a specific tool
    """
    request_id = generate_request_id()
    set_request_id(request_id)

    try:
        body = await request.json()
        logger.info(f"JSON-RPC request: method={body.get('method')}", extra={"request_id": request_id})

        # Extract JSON-RPC fields
        jsonrpc = body.get("jsonrpc", "2.0")
        method = body.get("method")
        params = body.get("params", {})
        rpc_id = body.get("id")

        # Route to appropriate JSON-RPC method
        if method == "initialize":
            result = await handle_initialize(params, request_id)
        elif method == "tools/list":
            result = await handle_tools_list(params, request_id)
        elif method == "tools/call":
            result = await handle_tools_call(params, request_id)
        else:
            return JSONResponse(
                status_code=200,
                content={
                    "jsonrpc": jsonrpc,
                    "id": rpc_id,
                    "error": {
                        "code": -32601,
                        "message": f"Method not found: {method}"
                    }
                }
            )

        # Return JSON-RPC success response
        return JSONResponse(
            status_code=200,
            content={
                "jsonrpc": jsonrpc,
                "id": rpc_id,
                "result": result
            }
        )

    except Exception as e:
        logger.exception(f"JSON-RPC error: {str(e)}", extra={"request_id": request_id})
        return JSONResponse(
            status_code=200,
            content={
                "jsonrpc": "2.0",
                "id": body.get("id") if "body" in locals() else None,
                "error": {
                    "code": -32603,
                    "message": f"Internal error: {str(e)}"
                }
            }
        )


async def handle_initialize(params: Dict[str, Any], request_id: str) -> Dict[str, Any]:
    """Handle MCP initialize method."""
    logger.info("MCP initialize", extra={"request_id": request_id})

    return {
        "protocolVersion": "2024-11-05",
        "serverInfo": {
            "name": "ToolChecker MCP Server",
            "version": "0.1.0"
        },
        "capabilities": {
            "tools": {}
        }
    }


async def handle_tools_list(params: Dict[str, Any], request_id: str) -> Dict[str, Any]:
    """Handle MCP tools/list method."""
    logger.info("MCP tools/list", extra={"request_id": request_id})

    return {
        "tools": [
            {
                "name": "tc_extract",
                "description": "Extract comparison specification from natural language query",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Natural language query describing what to compare"
                        }
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "tc_sources",
                "description": "Gather sources for tool comparison based on specification",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "comparison_spec": {
                            "type": "object",
                            "description": "Comparison specification from tc_extract"
                        },
                        "source_policy": {
                            "type": "string",
                            "enum": ["official_first", "balanced", "comprehensive"],
                            "description": "Source gathering policy"
                        }
                    },
                    "required": ["comparison_spec"]
                }
            },
            {
                "name": "tc_report",
                "description": "Generate comparison report in Notion-friendly markdown format",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "comparison_spec": {
                            "type": "object",
                            "description": "Comparison specification"
                        },
                        "sources": {
                            "type": "array",
                            "description": "Sources from tc_sources",
                            "items": {
                                "type": "object",
                                "description": "Source object with URL, title, and metadata"
                            }
                        },
                        "report_style": {
                            "type": "string",
                            "enum": ["concise", "detailed", "technical"],
                            "description": "Report detail level"
                        }
                    },
                    "required": ["comparison_spec", "sources"]
                }
            }
        ]
    }


async def handle_tools_call(params: Dict[str, Any], request_id: str) -> Dict[str, Any]:
    """Handle MCP tools/call method - maps to existing tool handlers."""
    tool_name = params.get("name")
    arguments = params.get("arguments", {})

    logger.info(f"MCP tools/call: {tool_name}", extra={"request_id": request_id})

    try:
        # Map to existing handlers
        if tool_name == "tc_extract":
            result = await handle_tc_extract(arguments, request_id)
        elif tool_name == "tc_sources":
            result = await handle_tc_sources(arguments, request_id)
        elif tool_name == "tc_report":
            result = await handle_tc_report(arguments, request_id)
        else:
            raise ValueError(f"Unknown tool: {tool_name}")

        # Return MCP tool result format
        return {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(result, indent=2)
                }
            ]
        }

    except Exception as e:
        logger.error(f"Tool call error: {str(e)}", extra={"request_id": request_id})
        return {
            "content": [
                {
                    "type": "text",
                    "text": f"Error: {str(e)}"
                }
            ],
            "isError": True
        }


# ============================================================================
# Hybrid POST /mcp Endpoint (supports both Custom and JSON-RPC)
# ============================================================================


@app.post("/mcp")
async def mcp_endpoint(request: Request):
    """
    Hybrid MCP endpoint that handles both:
    1. JSON-RPC 2.0 protocol (for MCP clients like ChatGPT)
    2. Legacy custom format (for development/testing)

    Detects the format by checking for "jsonrpc" field in body.
    """
    # Generate request ID
    request_id = generate_request_id()
    set_request_id(request_id)

    logger.info(f"POST /mcp request received", extra={"request_id": request_id})

    try:
        # Parse request body
        body = await request.json()

        # Log body in debug mode
        if settings.log_level.upper() == "DEBUG":
            logger.debug(f"Request body: {json.dumps(body)[:500]}", extra={"request_id": request_id})

        # Detect format: JSON-RPC vs Custom
        if "jsonrpc" in body:
            # JSON-RPC format - route to JSON-RPC handler
            logger.info("Detected JSON-RPC format, routing to JSON-RPC handler", extra={"request_id": request_id})

            jsonrpc = body.get("jsonrpc", "2.0")
            method = body.get("method")
            params = body.get("params", {})
            rpc_id = body.get("id")

            # Route to appropriate JSON-RPC method
            if method == "initialize":
                result = await handle_initialize(params, request_id)
            elif method == "tools/list":
                result = await handle_tools_list(params, request_id)
            elif method == "tools/call":
                result = await handle_tools_call(params, request_id)
            elif method == "endpoint":
                # Some clients may POST endpoint info - just acknowledge
                logger.info("Received endpoint method (no-op)", extra={"request_id": request_id})
                result = {"acknowledged": True}
            else:
                return JSONResponse(
                    status_code=200,
                    content={
                        "jsonrpc": jsonrpc,
                        "id": rpc_id,
                        "error": {
                            "code": -32601,
                            "message": f"Method not found: {method}"
                        }
                    }
                )

            # Return JSON-RPC success response
            return JSONResponse(
                status_code=200,
                content={
                    "jsonrpc": jsonrpc,
                    "id": rpc_id,
                    "result": result
                }
            )

        else:
            # Legacy custom format
            logger.info("Detected custom format", extra={"request_id": request_id})
            mcp_request = MCPRequest(**body)

            # Override request_id if provided
            if mcp_request.request_id:
                request_id = mcp_request.request_id
                set_request_id(request_id)

            logger.info(
                f"Processing tool: {mcp_request.tool}",
                extra={"request_id": request_id}
            )

            # Route to appropriate handler
            if mcp_request.tool == "tc_extract":
                result = await handle_tc_extract(mcp_request.arguments, request_id)
            elif mcp_request.tool == "tc_sources":
                result = await handle_tc_sources(mcp_request.arguments, request_id)
            elif mcp_request.tool == "tc_report":
                result = await handle_tc_report(mcp_request.arguments, request_id)
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unknown tool: {mcp_request.tool}"
                )

            logger.info(
                f"Tool {mcp_request.tool} completed successfully",
                extra={"request_id": request_id}
            )

            return MCPResponse(
                success=True,
                data=result,
                request_id=request_id
            ).model_dump()

    except CoreAPIError as e:
        logger.error(
            f"Core API error: {e.message}",
            extra={"request_id": request_id}
        )
        if settings.log_level.upper() == "DEBUG":
            logger.debug(f"Traceback: {traceback.format_exc()}", extra={"request_id": request_id})

        return JSONResponse(
            status_code=e.status_code or 500,
            content=MCPResponse(
                success=False,
                error=e.message,
                request_id=request_id,
                debug_code=e.debug_code
            ).model_dump()
        )

    except HTTPException as e:
        logger.error(
            f"HTTP error: {e.detail}",
            extra={"request_id": request_id}
        )
        if settings.log_level.upper() == "DEBUG":
            logger.debug(f"Traceback: {traceback.format_exc()}", extra={"request_id": request_id})

        return JSONResponse(
            status_code=e.status_code,
            content=MCPResponse(
                success=False,
                error=str(e.detail),
                request_id=request_id,
                debug_code="HTTP_ERROR"
            ).model_dump()
        )

    except Exception as e:
        logger.exception(
            f"Unexpected error: {str(e)}",
            extra={"request_id": request_id}
        )
        if settings.log_level.upper() == "DEBUG":
            logger.debug(f"Full traceback: {traceback.format_exc()}", extra={"request_id": request_id})

        return JSONResponse(
            status_code=500,
            content=MCPResponse(
                success=False,
                error="An unexpected error occurred. Please check logs for details.",
                request_id=request_id,
                debug_code="INTERNAL_ERROR"
            ).model_dump()
        )


# ============================================================================
# Tool Handlers
# ============================================================================


async def handle_tc_extract(arguments: Dict[str, Any], request_id: str) -> Dict[str, Any]:
    """
    Handle tc_extract tool invocation.

    Args:
        arguments: Tool arguments
        request_id: Request ID

    Returns:
        Tool result as dictionary
    """
    try:
        input_data = TCExtractInput(**arguments)

        logger.info(
            f"tc_extract: query={input_data.query[:50]}...",
            extra={"request_id": request_id}
        )

        # Call appropriate service
        if settings.mock_mode:
            logger.info("Using mock service", extra={"request_id": request_id})
            result = await MockService.extract(input_data, request_id)
        else:
            async with CoreAPIClient() as client:
                result = await client.extract(input_data)

        return result.model_dump()

    except Exception as e:
        logger.error(
            f"Error in tc_extract: {str(e)}",
            extra={"request_id": request_id}
        )
        raise CoreAPIError(
            f"Failed to process tc_extract: {str(e)}",
            debug_code="TC_EXTRACT_ERROR"
        )


async def handle_tc_sources(arguments: Dict[str, Any], request_id: str) -> Dict[str, Any]:
    """
    Handle tc_sources tool invocation.

    Args:
        arguments: Tool arguments
        request_id: Request ID

    Returns:
        Tool result as dictionary
    """
    try:
        input_data = TCSourcesInput(**arguments)

        logger.info(
            f"tc_sources: tools={input_data.comparison_spec.tools}, policy={input_data.source_policy}",
            extra={"request_id": request_id}
        )

        # Call appropriate service
        if settings.mock_mode:
            logger.info("Using mock service", extra={"request_id": request_id})
            result = await MockService.sources(input_data, request_id)
        else:
            async with CoreAPIClient() as client:
                result = await client.sources(input_data)

        return result.model_dump()

    except Exception as e:
        logger.error(
            f"Error in tc_sources: {str(e)}",
            extra={"request_id": request_id}
        )
        raise CoreAPIError(
            f"Failed to process tc_sources: {str(e)}",
            debug_code="TC_SOURCES_ERROR"
        )


async def handle_tc_report(arguments: Dict[str, Any], request_id: str) -> Dict[str, Any]:
    """
    Handle tc_report tool invocation.

    Args:
        arguments: Tool arguments
        request_id: Request ID

    Returns:
        Tool result as dictionary
    """
    try:
        input_data = TCReportInput(**arguments)

        logger.info(
            f"tc_report: style={input_data.report_style}, tools={input_data.comparison_spec.tools}",
            extra={"request_id": request_id}
        )

        # Call appropriate service
        if settings.mock_mode:
            logger.info("Using mock service", extra={"request_id": request_id})
            result = await MockService.report(input_data, request_id)
        else:
            async with CoreAPIClient() as client:
                result = await client.report(input_data)

        return result.model_dump()

    except Exception as e:
        logger.error(
            f"Error in tc_report: {str(e)}",
            extra={"request_id": request_id}
        )
        raise CoreAPIError(
            f"Failed to process tc_report: {str(e)}",
            debug_code="TC_REPORT_ERROR"
        )


# ============================================================================
# Debug Handler for Malformed Requests
# ============================================================================

@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def catch_all_debug_handler(request: Request, path: str):
    """
    Catch-all handler for debugging malformed requests.

    This catches requests to non-existent paths, including URL-encoded JSON
    that some clients mistakenly send as the path.
    """
    request_id = generate_request_id()
    set_request_id(request_id)

    # Decode URL-encoded path
    from urllib.parse import unquote
    decoded_path = unquote(path)

    logger.warning(
        f"Received request to unknown path: {path}",
        extra={"request_id": request_id}
    )

    if settings.log_level.upper() == "DEBUG":
        logger.debug(
            f"Path (raw): {path}\nPath (decoded): {decoded_path}\nMethod: {request.method}\nHeaders: {dict(request.headers)}",
            extra={"request_id": request_id}
        )

        # Try to read body if present
        try:
            body = await request.body()
            if body:
                logger.debug(f"Body: {body.decode()[:500]}", extra={"request_id": request_id})
        except:
            pass

    # Check if path looks like URL-encoded JSON
    if decoded_path.startswith("{") and "jsonrpc" in decoded_path:
        error_msg = (
            "It appears you sent JSON-RPC data in the URL path instead of the request body. "
            "Please send JSON-RPC requests to POST /mcp/messages with the data in the request body."
        )
        logger.error(error_msg, extra={"request_id": request_id})

        return JSONResponse(
            status_code=400,
            content={
                "error": error_msg,
                "hint": "Use POST /mcp/messages with JSON in request body",
                "received_path": path,
                "decoded_path": decoded_path[:200],
                "request_id": request_id
            }
        )

    # Generic 404 for other unknown paths
    return JSONResponse(
        status_code=404,
        content={
            "error": f"Path not found: /{path}",
            "available_endpoints": [
                "GET  /",
                "GET  /health",
                "GET  /mcp (SSE stream)",
                "POST /mcp (JSON-RPC or custom format)",
                "POST /mcp/messages (JSON-RPC)"
            ],
            "request_id": request_id
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        log_level=settings.log_level.lower(),
        proxy_headers=True,
        forwarded_allow_ips="*"
    )
