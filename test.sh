#!/bin/bash

# ToolChecker MCP Server Test Runner

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}Running ToolChecker MCP Server Tests${NC}"
echo ""

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo -e "${RED}Virtual environment not found. Run ./run.sh first.${NC}"
    exit 1
fi

# Set test environment
export MOCK_MODE=true
export LOG_LEVEL=DEBUG

# Run tests
echo -e "${YELLOW}Running pytest...${NC}"
pytest -v --tb=short

# Check exit code
if [ $? -eq 0 ]; then
    echo ""
    echo -e "${GREEN}✓ All tests passed!${NC}"
else
    echo ""
    echo -e "${RED}✗ Some tests failed.${NC}"
    exit 1
fi

# Optional: Run with coverage
if [ "$1" == "--coverage" ]; then
    echo ""
    echo -e "${YELLOW}Running tests with coverage...${NC}"
    pytest --cov=app --cov-report=term-missing --cov-report=html
    echo -e "${GREEN}Coverage report generated in htmlcov/index.html${NC}"
fi
