# ChatGPT Developer Mode Integration Guide

Complete guide for integrating ToolChecker MCP Server with ChatGPT Developer Mode.

## Quick Start

### 1. Start Local Server

```bash
cd toolchecker-mcp
./run.sh
```

Server will start at `http://localhost:8000`

### 2. Expose via ngrok

```bash
# Install ngrok (Mac)
brew install ngrok/ngrok/ngrok

# Configure authtoken
ngrok config add-authtoken YOUR_TOKEN_HERE

# Start tunnel
ngrok http 8000
```

Copy the HTTPS forwarding URL (e.g., `https://abc123.ngrok-free.app`)

### 3. Add to ChatGPT

In ChatGPT Developer Mode, add MCP server with URL:
```
https://YOUR-NGROK-URL.ngrok-free.app/mcp
```

### 4. Use Tools

Ask ChatGPT:
- "Use tc_extract to compare ChatGPT and Claude"
- "Gather sources about Slack vs Microsoft Teams"
- "Generate a comparison report for Notion and Confluence"

## Protocol Implementation

### Endpoints

The server implements MCP protocol with these endpoints:

1. **GET /mcp** - SSE Stream
   - Returns: `Content-Type: text/event-stream`
   - Sends initial `endpoint` event with `/mcp/messages` URI
   - Maintains connection with periodic pings

2. **POST /mcp** - Hybrid Endpoint
   - Accepts both JSON-RPC and custom formats
   - Auto-detects format based on `"jsonrpc"` field
   - Supports: `initialize`, `tools/list`, `tools/call`, `endpoint`

3. **POST /mcp/messages** - JSON-RPC Only
   - Standard MCP JSON-RPC endpoint
   - Methods: `initialize`, `tools/list`, `tools/call`

### Connection Flow

```
ChatGPT → GET /mcp (SSE)
         ↓
Server sends: event: endpoint
         data: {"jsonrpc":"2.0","method":"endpoint","params":{"uri":"/mcp/messages"}}
         ↓
ChatGPT → POST /mcp (initialize)
         {"jsonrpc":"2.0","id":1,"method":"initialize","params":{...}}
         ↓
Server ← {"jsonrpc":"2.0","id":1,"result":{...}}
         ↓
ChatGPT → POST /mcp (tools/list)
         ↓
Server ← {... "result":{"tools":[...]}}
         ↓
ChatGPT → POST /mcp (tools/call)
         {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"tc_extract",...}}
         ↓
Server ← {"jsonrpc":"2.0","id":3,"result":{"content":[...]}}
```

## Testing

### Test SSE Endpoint

```bash
curl -i -N -H "Accept: text/event-stream" http://localhost:8000/mcp
```

**Expected Output:**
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

### Test JSON-RPC Methods

**Initialize:**
```bash
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}'
```

**Tools List:**
```bash
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'
```

**Tool Call:**
```bash
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc":"2.0",
    "id":3,
    "method":"tools/call",
    "params":{
      "name":"tc_extract",
      "arguments":{"query":"Compare ChatGPT and Claude"}
    }
  }'
```

### Test via ngrok

Replace `http://localhost:8000` with your ngrok URL:

```bash
curl -i -N -H "Accept: text/event-stream" https://YOUR-NGROK-URL.ngrok-free.app/mcp
```

## Troubleshooting

### Issue: "Expected Content-Type text/event-stream"

**Symptom:** ChatGPT can't connect to MCP server

**Diagnosis:**
```bash
curl -i -H "Accept: text/event-stream" https://YOUR-NGROK-URL.ngrok-free.app/mcp
```

**Expected:** `Content-Type: text/event-stream`

**If you get JSON instead:**
- Check that you're using the `/mcp` path (not `/mcp/messages`)
- Verify server is running: `curl http://localhost:8000/health`
- Check ngrok tunnel: `curl https://YOUR-NGROK-URL.ngrok-free.app/health`

### Issue: POST /mcp returns 500 Error

**Symptom:** Server crashes on requests

**Solution:**

1. Enable debug logging:
   ```bash
   # In .env
   LOG_LEVEL=DEBUG
   ```

2. Restart server and check logs:
   ```bash
   ./run.sh
   # Server logs will show full traceback
   ```

3. Verify Python syntax:
   ```bash
   python3 -m py_compile app/main.py
   ```

### Issue: URL-encoded paths (/%7B%22jsonrpc...)

**Symptom:** Requests to weird URL-encoded paths

**Cause:** Client sending JSON in URL instead of body

**Server Response:** Automatically detected and returns helpful error:
```json
{
  "error": "It appears you sent JSON-RPC data in the URL path instead of the request body.",
  "hint": "Use POST /mcp/messages with JSON in request body",
  "received_path": "%7B%22jsonrpc%22...",
  "decoded_path": "{\"jsonrpc\"...",
  "request_id": "tc_..."
}
```

### Issue: Tools not appearing in ChatGPT

**Diagnosis:**

1. Check tools/list works:
   ```bash
   curl -X POST http://localhost:8000/mcp \
     -H "Content-Type: application/json" \
     -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'
   ```

2. Verify 3 tools are returned:
   - tc_extract
   - tc_sources
   - tc_report

3. Check ChatGPT connection status in Developer Mode

### Issue: ngrok URL changes

**Symptom:** URL is different each time

**Cause:** ngrok free tier uses dynamic URLs

**Solutions:**
1. Use ngrok paid plan for static domain
2. Deploy to permanent server (DigitalOcean, AWS, etc.)
3. Use Cloudflare Tunnel (free static URL)

## Debug Mode

Enable comprehensive logging:

```bash
# .env file
LOG_LEVEL=DEBUG
```

Debug logs include:
- Full request body (first 500 chars)
- Complete stack traces
- JSON-RPC routing decisions
- Malformed path detection

Example debug output:
```
INFO: POST /mcp request received request_id=tc_abc123
DEBUG: Request body: {"jsonrpc":"2.0","method":"initialize"...}
INFO: Detected JSON-RPC format, routing to JSON-RPC handler
INFO: JSON-RPC request: method=initialize request_id=tc_abc123
INFO: MCP initialize request_id=tc_abc123
```

## Production Deployment

For production use, deploy to a server with HTTPS:

### Option 1: DigitalOcean/AWS/GCP

1. Deploy FastAPI app
2. Configure nginx/caddy for HTTPS
3. Set environment variables
4. Use supervisor/systemd to keep running

### Option 2: Railway/Render/Fly.io

1. Connect GitHub repo
2. Set environment variables
3. Deploy automatically

### Option 3: Docker

```dockerfile
FROM python:3.9
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Security Considerations

### For Production

1. **CORS:** Restrict origins in `app/main.py`:
   ```python
   allow_origins=["https://chat.openai.com"]
   ```

2. **Authentication:** Add API key middleware if needed

3. **Rate Limiting:** Add rate limiting to prevent abuse

4. **HTTPS:** Use HTTPS only (Let's Encrypt/Cloudflare)

5. **Environment Variables:** Never commit `.env` to git

## Monitoring

### Local Development

- **ngrok web UI:** http://localhost:4040
  - View all requests/responses
  - Replay requests
  - Inspect headers

- **Server logs:**
  - Stdout from `./run.sh`
  - Request IDs for tracing

### Production

- Set up logging aggregation (Datadog, LogDNA, etc.)
- Monitor with APM tools
- Track request IDs through system

## Available Tools

### tc_extract

Extract comparison specification from natural language.

**Input:**
```json
{
  "query": "Compare ChatGPT and Claude for content writing"
}
```

**Output:**
```json
{
  "comparison_spec": {
    "tools": ["ChatGPT", "Claude"],
    "decision_criteria": [...],
    "followup_questions": [...],
    "assumptions": [...]
  }
}
```

### tc_sources

Gather sources for comparison.

**Input:**
```json
{
  "comparison_spec": {...},
  "source_policy": "official_only"
}
```

**Output:**
```json
{
  "sources": [
    {
      "title": "...",
      "url": "...",
      "type": "official_docs",
      ...
    }
  ]
}
```

### tc_report

Generate comparison report.

**Input:**
```json
{
  "comparison_spec": {...},
  "sources": [...],
  "report_style": "detailed"
}
```

**Output:**
```json
{
  "report": {
    "markdown_content": "# Comparison Report\n\n...",
    "summary": {...},
    "coverage": {...}
  }
}
```

## FAQ

### Q: Can I use both /mcp and /mcp/messages?

Yes. Both endpoints support JSON-RPC:
- `/mcp` - Hybrid (auto-detects format)
- `/mcp/messages` - JSON-RPC only

ChatGPT typically uses `/mcp` for both SSE and POST requests.

### Q: What's the difference between Mock and Production mode?

- **Mock Mode** (`MOCK_MODE=true`): Returns dummy data, no external API calls
- **Production Mode** (`MOCK_MODE=false`): Calls real Core API

Mock mode is perfect for:
- Testing ChatGPT integration
- Development without Core API
- Demonstrations

### Q: How do I know if ChatGPT is using the tools?

1. Check server logs for `tools/call` requests
2. Use ngrok web UI (http://localhost:4040) to see all traffic
3. Enable `LOG_LEVEL=DEBUG` for detailed logging

### Q: Can I deploy without ngrok?

Yes! ngrok is only for local development. For production:
- Deploy to cloud server with public IP
- Use your own domain
- Configure HTTPS

## Support

- **Documentation:** See README.md, MCP_PROTOCOL.md
- **Logs:** Check request_id in logs for tracing
- **Issues:** Enable DEBUG logging for diagnostics

---

**Version:** 0.2.0
**Last Updated:** 2026-01-17
**Protocol:** MCP (Model Context Protocol) 2024-11-05
