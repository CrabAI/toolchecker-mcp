# MCP Protocol Implementation Guide

This document describes how the ToolChecker MCP Server implements the Model Context Protocol (MCP) for integration with ChatGPT Developer Mode and other MCP-compatible clients.

## Protocol Overview

The MCP protocol uses a combination of:
1. **SSE (Server-Sent Events)** for persistent connections
2. **JSON-RPC 2.0** for request/response communication

## Endpoints

### 1. GET /mcp - SSE Stream Endpoint

**Purpose:** Establishes a persistent Server-Sent Events connection.

**Headers:**
- Request: `Accept: text/event-stream`
- Response: `Content-Type: text/event-stream; charset=utf-8`

**Behavior:**
- Sends initial `endpoint` event with the JSON-RPC endpoint URI
- Maintains connection with periodic ping events (every 30 seconds)
- Keeps connection alive until client disconnects

**Example Request:**
```bash
curl -i -N -H "Accept: text/event-stream" http://localhost:8000/mcp
```

**Example Response:**
```
HTTP/1.1 200 OK
content-type: text/event-stream; charset=utf-8
cache-control: no-cache
connection: keep-alive

event: endpoint
data: {"jsonrpc": "2.0", "method": "endpoint", "params": {"uri": "/mcp/messages"}}

event: ping
data: {}
```

### 2. POST /mcp/messages - JSON-RPC Endpoint

**Purpose:** Handles all JSON-RPC 2.0 method calls.

**Headers:**
- Request: `Content-Type: application/json`
- Response: `Content-Type: application/json`

**Supported Methods:**
- `initialize` - Initialize MCP session
- `tools/list` - List available tools
- `tools/call` - Execute a tool

## JSON-RPC Methods

### Method: initialize

**Purpose:** Initialize the MCP session and exchange capabilities.

**Request:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "protocolVersion": "2024-11-05",
    "clientInfo": {
      "name": "ChatGPT",
      "version": "1.0.0"
    }
  }
}
```

**Response:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": "2024-11-05",
    "serverInfo": {
      "name": "ToolChecker MCP Server",
      "version": "0.1.0"
    },
    "capabilities": {
      "tools": {}
    }
  }
}
```

### Method: tools/list

**Purpose:** Get list of available tools with their schemas.

**Request:**
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/list",
  "params": {}
}
```

**Response:**
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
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
              "enum": ["official_only", "include_community", "comprehensive"],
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
              "description": "Sources from tc_sources"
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
}
```

### Method: tools/call

**Purpose:** Execute a specific tool with given arguments.

**Request:**
```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "tc_extract",
    "arguments": {
      "query": "Compare ChatGPT and Claude AI for content writing"
    }
  }
}
```

**Response (Success):**
```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\"comparison_spec\": {\"tools\": [\"ChatGPT\", \"Claude\"], ...}}"
      }
    ]
  }
}
```

**Response (Error):**
```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "Error: Invalid query format"
      }
    ],
    "isError": true
  }
}
```

## Error Handling

### JSON-RPC Errors

**Method Not Found:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "error": {
    "code": -32601,
    "message": "Method not found: unknown_method"
  }
}
```

**Internal Error:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "error": {
    "code": -32603,
    "message": "Internal error: Connection timeout"
  }
}
```

## Connection Flow

```
1. Client → Server: GET /mcp (Accept: text/event-stream)
   ├─ Server establishes SSE connection
   └─ Server sends endpoint event with "/mcp/messages"

2. Client → Server: POST /mcp/messages (initialize)
   └─ Server responds with capabilities

3. Client → Server: POST /mcp/messages (tools/list)
   └─ Server responds with tool definitions

4. Client → Server: POST /mcp/messages (tools/call)
   ├─ Server executes tool
   └─ Server responds with result

5. SSE connection maintained with periodic pings
```

## Testing

### Test SSE Connection
```bash
curl -i -N -H "Accept: text/event-stream" http://localhost:8000/mcp
```

### Test Initialize
```bash
curl -X POST http://localhost:8000/mcp/messages \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","clientInfo":{"name":"test","version":"1.0"}}}'
```

### Test Tools List
```bash
curl -X POST http://localhost:8000/mcp/messages \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'
```

### Test Tool Call
```bash
curl -X POST http://localhost:8000/mcp/messages \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"tc_extract","arguments":{"query":"Compare ChatGPT and Claude"}}}'
```

## Implementation Details

### SSE Generator
- Yields events in SSE format: `event: TYPE\ndata: JSON\n\n`
- Maintains connection with `asyncio.sleep()` and periodic pings
- Handles client disconnection gracefully

### JSON-RPC Handler
- Validates `jsonrpc`, `method`, `params`, `id` fields
- Routes to appropriate method handler
- Returns proper JSON-RPC response format
- Maps tool calls to existing internal handlers

### Tool Mapping
- `tools/call` → `handle_tc_extract/sources/report`
- Internal handlers remain unchanged
- Result wrapped in MCP content format

## Compatibility

- **Protocol Version:** 2024-11-05
- **ChatGPT Developer Mode:** ✅ Compatible
- **MCP Specification:** SSE + JSON-RPC 2.0
- **Backwards Compatibility:** Legacy POST /mcp endpoint retained for testing

## Security Considerations

- CORS enabled for all origins (restrict in production)
- No authentication on MCP endpoints (add if needed)
- Request/response logged with request IDs
- Sensitive data masked in logs

## Monitoring

- SSE connections logged on establish/disconnect
- Each JSON-RPC call logged with method and request_id
- Tool execution tracked through existing logging
- ngrok web UI at http://localhost:4040 for tunnel monitoring

---

**Protocol Reference:** Based on MCP (Model Context Protocol) specification
**Version:** 0.1.0
**Last Updated:** 2026-01-17
