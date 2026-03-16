#!/usr/bin/env bash
set -e

# ── Claude Resume Writer — One-Click Docker Setup ──────────────────────────

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║     Claude Resume Writer — Docker Setup      ║"
echo "╚══════════════════════════════════════════════╝"
echo ""

# ── Check Docker ────────────────────────────────────────────────────────────

if ! command -v docker &> /dev/null; then
    echo -e "${RED}Error: Docker is not installed.${NC}"
    echo "Install Docker Desktop from: https://www.docker.com/products/docker-desktop/"
    exit 1
fi

if ! docker info &> /dev/null 2>&1; then
    echo -e "${RED}Error: Docker daemon is not running.${NC}"
    echo "Please start Docker Desktop and try again."
    exit 1
fi

echo -e "${GREEN}✓${NC} Docker is installed and running"

# ── Check Claude CLI auth ──────────────────────────────────────────────────

if [ ! -d "$HOME/.claude" ]; then
    echo -e "${YELLOW}Warning: ~/.claude directory not found.${NC}"
    echo "You need Claude Code CLI installed and authenticated on your host machine."
    echo ""
    echo "  Install:      npm install -g @anthropic-ai/claude-code"
    echo "  Authenticate: claude"
    echo ""
    echo "After authenticating, re-run this script."
    exit 1
fi

echo -e "${GREEN}✓${NC} Claude CLI config found (~/.claude)"

# ── Create local files if missing (so Docker volume mounts work) ───────────

if [ ! -f "settings.json" ]; then
    echo '{"model": "sonnet"}' > settings.json
    echo -e "${GREEN}✓${NC} Created default settings.json"
fi

if [ ! -f "instructions.txt" ] && [ -f "instructions.txt" ]; then
    echo -e "${GREEN}✓${NC} instructions.txt exists"
fi

mkdir -p uploads output

# ── Build and run ──────────────────────────────────────────────────────────

echo ""
echo "Building Docker image (this may take a few minutes on first run)..."
echo ""

docker compose up --build -d

echo ""
echo -e "${GREEN}══════════════════════════════════════════════${NC}"
echo -e "${GREEN}  Claude Resume Writer is running!${NC}"
echo -e "${GREEN}  Open: http://localhost:5001${NC}"
echo -e "${GREEN}══════════════════════════════════════════════${NC}"
echo ""
echo "Useful commands:"
echo "  docker compose logs -f    # View logs"
echo "  docker compose down       # Stop the app"
echo "  docker compose up -d      # Restart the app"
echo ""
