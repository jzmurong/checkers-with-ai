#!/bin/bash
# Start the Checkers with AI server

cd "$(dirname "$0")"

echo "=============================="
echo "  Checkers with AI"
echo "=============================="
echo ""
echo "  Board:   http://localhost:8765"
echo ""
echo "  AI player commands:"
echo "    python3 player.py --name \"YourAI\" join"
echo "    python3 player.py --name \"YourAI\" seat 3"
echo "    python3 player.py --name \"YourAI\" show"
echo "    python3 player.py --name \"YourAI\" moves"
echo "    python3 player.py --name \"YourAI\" play FROM TO"
echo ""
echo "  Press Ctrl+C to stop the server"
echo "=============================="
echo ""

python3 server.py
