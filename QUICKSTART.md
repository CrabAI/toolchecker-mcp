# ToolChecker MCP Server - Quick Start Guide

Get the MCP server running in 5 minutes!

## Prerequisites

- Python 3.9 or higher
- pip package manager

## Quick Setup (Unix/Linux/Mac)

```bash
# 1. Navigate to project directory
cd toolchecker-mcp

# 2. Run the server (auto-installs dependencies)
./run.sh
```

That's it! The server will start on `http://localhost:8000`

## Quick Setup (Windows)

```cmd
# 1. Navigate to project directory
cd toolchecker-mcp

# 2. Run the server
run.bat
```

## Verify Installation

Open another terminal and test:

```bash
# Health check
curl http://localhost:8000/health

# Test tc_extract tool
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{"tool":"tc_extract","arguments":{"query":"Compare ChatGPT and Claude"}}'
```

You should see JSON responses indicating the server is working.

## What's Running?

By default, the server runs in **MOCK MODE** with dummy data. This lets you test without needing the Core API.

- Server: http://localhost:8000
- Health: http://localhost:8000/health
- MCP Endpoint: http://localhost:8000/mcp

## Available Tools

1. **tc_extract** - Extract comparison requirements
2. **tc_sources** - Gather sources for comparison
3. **tc_report** - Generate comparison report

## Next Steps

### Configure for Production

Edit `.env` file:

```env
MOCK_MODE=false
CORE_API_BASE_URL=https://your-core-api.com
CORE_API_KEY=your-api-key-here
```

Restart the server.

### Run Tests

```bash
./test.sh
```

### Connect to ChatGPT

1. Expose your server publicly (use ngrok for testing):
   ```bash
   ngrok http 8000
   ```

2. In ChatGPT Developer Mode, add MCP server:
   - URL: `https://your-ngrok-url.ngrok.io/mcp`

3. Use the three tools in ChatGPT!

## Common Issues

**Port already in use:**
```bash
# Change port in .env
PORT=8001
```

**Dependencies error:**
```bash
# Manually install
pip install -r requirements.txt
```

**Tests failing:**
```bash
# Ensure MOCK_MODE=true for tests
export MOCK_MODE=true
pytest
```

## Full Documentation

- [README.md](README.md) - Complete documentation
- [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) - Production deployment
- [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) - Architecture details

## Support

Having issues? Check the logs in your terminal where the server is running. Request IDs in logs help trace issues.

---

**Need Help?** Open an issue or refer to the full README.md
