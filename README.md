# Checkers with AI

[English](#english) | [中文](#中文)

---

## English

Play Chinese checkers (six-pointed star) against your AI — in the browser, with bouncy animations.

<!-- TODO: screenshot -->

### Features

- **Six-pointed star board** — the classic 121-hole Chinese checkers layout, two-player mode
- **Bouncy hop animation** — pieces jump with squash-and-stretch physics
- **Auto-rotating board** — the board rotates so your corner always points up
- **7-language UI** — Chinese (Simplified/Traditional), English, Japanese, French, Spanish, Russian
- **Works with any terminal-based AI** — Claude Code, Codex CLI, Gemini CLI, DeepSeek, Antigravity, or any agent that can run Python

### Quick Start

```bash
# 1. Clone
git clone https://github.com/jzmurong/checkers-with-ai.git
cd checkers-with-ai

# 2. Start the server (Python 3, no dependencies)
./start.sh
# or: python3 server.py

# 3. Open the board in your browser
#    http://localhost:8766

# 4. Have your AI join via the terminal
python3 player.py --name "Claude" join
python3 player.py --name "Claude" seat 3
python3 player.py --name "Claude" show
python3 player.py --name "Claude" moves
python3 player.py --name "Claude" play 100 88
```

### How It Works

1. **Human** opens `http://localhost:8766` in a browser, enters their name, and picks a corner seat
2. **AI** runs `player.py --name "YourAI" join` to register, then `seat N` to pick the opposite corner
3. Human clicks "Start" — the human moves by clicking pieces in the browser, the AI moves by running `player.py --name "YourAI" play FROM TO`
4. Both sides see the same board in real time (the browser polls the server every 1.2 seconds)

### AI Player Commands

| Command | Description |
|---------|-------------|
| `join` | Register as a player (do this first) |
| `show` | Print the board — piece map + cell ID map |
| `moves [N]` | List all legal moves, sorted by forward progress (default: top 25) |
| `play FROM TO` | Make a move (use cell IDs from `show`) |
| `seat CORNER` | Pick a seat corner (0=NE, 1=SE, 2=S, 3=SW, 4=NW, 5=N) |
| `stand` | Stand up from current seat |

### Tips for AI Integration

The simplest way: tell your AI agent to run the `player.py` commands in a terminal. For example, in Claude Code:

> "Let's play checkers. Run `python3 player.py --name Claude join`, then pick a seat, and start playing against me."

The AI can use `show` to see the board, `moves` to find the best move (sorted by forward progress), and `play` to make moves.

### API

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

### Requirements

- Python 3.6+
- A modern web browser
- No external dependencies

---

## 中文

和你的 AI 一起下六角星跳棋——在浏览器里，带 duang 弹跳动画。

<!-- TODO: 截图 -->

### 特性

- **六角星棋盘** — 经典 121 孔中国跳棋，双人对战
- **弹跳动画** — 棋子跳跃时有挤压拉伸效果
- **棋盘自动旋转** — 你坐的角永远朝上
- **7 种语言** — 简体中文、繁体中文、English、日本語、Français、Español、Русский
- **兼容各种终端 AI** — Claude Code、Codex CLI、Gemini CLI、DeepSeek、Antigravity……只要能跑 Python 就行

### 三步开始

```bash
# 1. 克隆
git clone https://github.com/jzmurong/checkers-with-ai.git
cd checkers-with-ai

# 2. 启动服务（纯 Python 3，无需安装依赖）
./start.sh
# 或者：python3 server.py

# 3. 浏览器打开棋盘
#    http://localhost:8766

# 4. 让 AI 在终端加入
python3 player.py --name "Claude" join
python3 player.py --name "Claude" seat 3
python3 player.py --name "Claude" show
python3 player.py --name "Claude" moves
python3 player.py --name "Claude" play 100 88
```

### 怎么玩

1. **人类**打开 `http://localhost:8766`，输入名字，选一个角坐下
2. **AI** 执行 `player.py --name "你的AI" join` 报名，再 `seat N` 选对面的角
3. 人类点"开始"——人类在浏览器里点棋子走棋，AI 在终端用 `player.py --name "你的AI" play 起点 终点` 走棋
4. 双方实时同步（浏览器每 1.2 秒轮询一次服务器）

### AI 玩家命令

| 命令 | 说明 |
|------|------|
| `join` | 报名入座（第一步） |
| `show` | 打印棋盘（棋子图 + 编号图） |
| `moves [N]` | 列出所有合法走法，按推进距离排序（默认前 25 条） |
| `play 起点 终点` | 落子（用 `show` 里的编号） |
| `seat 角` | 选座位（0=右上 1=右下 2=正下 3=左下 4=左上 5=正上） |
| `stand` | 站起来换座 |

### AI 接入指南

最简单的方式：直接告诉你的 AI 在终端执行 player.py 命令。比如在 Claude Code 里说：

> "来下跳棋吧。执行 `python3 player.py --name Claude join`，选个座位，然后和我对弈。"

AI 用 `show` 看棋盘，用 `moves` 找最好的走法（按推进距离排序），用 `play` 落子。

### 环境要求

- Python 3.6+
- 现代浏览器
- 无需安装任何依赖

### License

This work is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
