#!/bin/bash

# ToolChecker MCP Server Runner Script

set -e

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}Starting ToolChecker MCP Server...${NC}"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Virtual environment not found. Creating...${NC}"
    python3 -m venv venv
    echo -e "${GREEN}Virtual environment created.${NC}"
fi

# Activate virtual environment
echo -e "${YELLOW}Activating virtual environment...${NC}"
source venv/bin/activate

# Install/upgrade dependencies
echo -e "${YELLOW}Installing dependencies...${NC}"
pip install -q --upgrade pip
pip install -q -r requirements.txt

# Check if .env exists
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}.env file not found. Copying from .env.example...${NC}"
    cp .env.example .env
    echo -e "${GREEN}.env file created. Please edit it with your settings.${NC}"
fi

# Load environment variables
if [ -f ".env" ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Print configuration
echo -e "${GREEN}Configuration:${NC}"
echo -e "  Mock Mode: ${MOCK_MODE:-true}"
echo -e "  Host: ${HOST:-0.0.0.0}"
echo -e "  Port: ${PORT:-8000}"
echo -e "  Log Level: ${LOG_LEVEL:-INFO}"

# Run the server
echo -e "${GREEN}Starting server on http://${HOST:-0.0.0.0}:${PORT:-8000}${NC}"
echo -e "${YELLOW}Press Ctrl+C to stop${NC}"
echo ""

python -m app.main
