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

# ── Create local files if missing (so Docker volume mounts work) ───────────

if [ ! -f "settings.json" ]; then
    echo '{"model": "sonnet"}' > settings.json
    echo -e "${GREEN}✓${NC} Created default settings.json"
fi

mkdir -p uploads output

# ── Create .claude dirs if missing (for volume mounts) ─────────────────────

mkdir -p "$HOME/.claude"

if [ ! -f "$HOME/.claude.json" ]; then
    echo '{}' > "$HOME/.claude.json"
fi

# ── Build and run ──────────────────────────────────────────────────────────

echo ""
echo "Building Docker image (this may take a few minutes on first run)..."
echo ""

docker compose up --build -d

# ── Check if Claude CLI is authenticated inside the container ──────────────

echo ""
echo "Checking Claude CLI authentication..."

if docker compose exec -T app claude -p "hi" --output-format text --max-turns 1 > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Claude CLI is authenticated"
else
    echo -e "${YELLOW}Claude CLI is not logged in. Launching login inside the container...${NC}"
    echo "A browser window will open — log in with your Claude account."
    echo ""
    docker compose exec app claude login
    echo ""
    echo -e "${GREEN}✓${NC} Authentication complete"
fi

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
