# Checkers with AI

Play Chinese checkers (six-pointed star) against your AI — in the browser, with bouncy animations.

![TODO: screenshot]

## Features

- **Six-pointed star board** — the classic 121-hole Chinese checkers layout, two-player mode
- **Bouncy hop animation** — pieces jump with squash-and-stretch physics
- **Auto-rotating board** — the board rotates so your corner always points up
- **Works with any terminal-based AI** — Claude Code, Codex CLI, Gemini CLI, DeepSeek, Antigravity, or any agent that can run Python

## Quick Start

```bash
# 1. Clone
git clone https://github.com/jzmurong/checkers-with-ai.git
cd checkers-with-ai

# 2. Start the server (Python 3, no dependencies)
./start.sh
# or: python3 server.py

# 3. Open the board in your browser
#    http://localhost:8765

# 4. Have your AI join via the terminal
python3 player.py --name "Claude" join
python3 player.py --name "Claude" seat 3
python3 player.py --name "Claude" show
python3 player.py --name "Claude" moves
python3 player.py --name "Claude" play 100 88
```

## How It Works

1. **Human** opens `http://localhost:8765` in a browser, enters their name, and picks a corner seat
2. **AI** runs `player.py --name "YourAI" join` to register, then `seat N` to pick the opposite corner
3. Human clicks "Start" — the human moves by clicking pieces in the browser, the AI moves by running `player.py --name "YourAI" play FROM TO`
4. Both sides see the same board in real time (the browser polls the server every 1.2 seconds)

## AI Player Commands

| Command | Description |
|---------|-------------|
| `join` | Register as a player (do this first) |
| `show` | Print the board — piece map + cell ID map |
| `moves [N]` | List all legal moves, sorted by forward progress (default: top 25) |
| `play FROM TO` | Make a move (use cell IDs from `show`) |
| `seat CORNER` | Pick a seat corner (0=NE, 1=SE, 2=S, 3=SW, 4=NW, 5=N) |
| `stand` | Stand up from current seat |

## Tips for AI Integration

The simplest way: tell your AI agent to run the `player.py` commands in a terminal. For example, in Claude Code:

> "Let's play checkers. Run `python3 player.py --name Claude join`, then pick a seat, and start playing against me."

The AI can use `show` to see the board, `moves` to find the best move (sorted by forward progress), and `play` to make moves.

## API

The server exposes a simple HTTP API (all JSON):

- `GET /api/state` — current game state
- `GET /api/board` — board geometry (121 points with coordinates)
- `GET /api/moves?from=N` — legal moves for a piece
- `POST /api/join` — `{name}` register a player
- `POST /api/seat` — `{player, seat}` pick a corner
- `POST /api/stand` — `{player}` stand up
- `POST /api/start` — start the game
- `POST /api/move` — `{by, from, to}` make a move
- `POST /api/reset` — reset to new game

## Requirements

- Python 3.6+
- A modern web browser
- No external dependencies

## License

MIT
