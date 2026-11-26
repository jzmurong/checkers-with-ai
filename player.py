"""AI player terminal tool for Chinese checkers.

Usage:
  python3 player.py --name YOUR_NAME join            Join the game
  python3 player.py --name YOUR_NAME show            Show board (pieces + cell IDs)
  python3 player.py --name YOUR_NAME moves [N]       List legal moves sorted by forward progress (default 25)
  python3 player.py --name YOUR_NAME play FROM TO    Make a move
  python3 player.py --name YOUR_NAME seat CORNER     Pick a seat (0=NE 1=SE 2=S 3=SW 4=NW 5=N)
  python3 player.py --name YOUR_NAME stand           Stand up from seat
"""
import argparse
import json
import sys
import urllib.error
import urllib.request

import engine

BASE = "http://localhost:8765"
ME = None   # set by --name


def api(path, body=None):
    if body is None:
        req = urllib.request.Request(BASE + path)
    else:
        req = urllib.request.Request(
            BASE + path,
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
    try:
        with urllib.request.urlopen(req) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)


def rotate_point(x, y, z, k):
    """Rotate visually clockwise by k*60 degrees (to put your corner on top)."""
    k = k % 6
    for _ in range(k):
        x, y, z = -y, -z, -x
    return x, y, z


def col(i, unit):
    x, y, _ = engine.POINTS[i]
    return (2 * x + y + 12) * unit


def draw(cell, unit, width, rotation=0):
    rotated = [rotate_point(*engine.POINTS[i], rotation) for i in range(len(engine.POINTS))]
    lines = []
    for y in range(-8, 9):
        row = [i for i, rp in enumerate(rotated) if rp[1] == y]
        line = [" "] * (26 * unit + width)
        for i in row:
            rx, ry, _ = rotated[i]
            c = (2 * rx + ry + 12) * unit
            line[c:c + width] = list(cell(i).rjust(width))
        lines.append("".join(line).rstrip())
    return "\n".join(lines)


def join_game():
    r = api("/api/join", {"name": ME})
    if "error" in r:
        print("Join failed:", r["error"])
    else:
        players = r.get("players", [])
        print(f"Joined as: {ME}")
        print(f"Players: {', '.join(players)}")
        print(f"Phase: {r['phase']}")


def show():
    st = api("/api/state")
    seats = st["seats"]
    players = st.get("players", [])
    print(f"Phase: {st['phase']}  Turn: {st['turn']}  Moves: {st['move_count']}")
    counts = st.get("counts", {})
    if counts:
        parts = [f"{p} {counts.get(p, 0)} steps" for p in players]
        print(f"  Steps: {' / '.join(parts)}")
    score = st.get("score", {})
    if score and any(score.get(p, 0) for p in players):
        parts = [f"{p} {score.get(p, 0)}" for p in players]
        print(f"  Score: {' : '.join(parts)}")
    for who in players:
        s = seats.get(who)
        if s is not None:
            goal = engine.target_corner(s)
            print(f"  {who}: seat {engine.CORNER_NAMES[s]}({engine.CORNER_COLORS[s]}) -> goal {engine.CORNER_NAMES[goal]}")
    if st["last_move"]:
        lm = st["last_move"]
        print(f"  Last move: {lm['by']} {' -> '.join(map(str, lm['path']))}")
    if st["winner"]:
        print(f"  Winner: {st['winner']}")
    if st["phase"] == "finishing":
        winner = st["winner"]
        behind = [p for p in players if p != winner][0] if players else "?"
        if counts:
            print(f"  {winner} arrived at step {counts.get(winner, '?')}, {behind} still walking (step {counts.get(behind, '?')})")
        else:
            print(f"  {winner} arrived, {behind} still walking")
    pieces = st["pieces"]
    last_to = st["last_move"]["path"][-1] if st["last_move"] else None

    # Rotate board so my corner is on top
    my_seat = seats.get(ME)
    rotation = (5 - my_seat + 6) % 6 if my_seat is not None else 0
    if rotation:
        print(f"  View rotated: my corner ({engine.CORNER_NAMES[my_seat]}) on top")

    # Build mark map: first letter of each player name, uppercase for mine, lowercase for last move
    mark_map = {}
    for p in players:
        mark_map[p] = p[0].upper() if p == ME else p[0].upper()
    # If both players have the same initial, use 1/2
    if len(players) == 2 and players[0][0].upper() == players[1][0].upper():
        mark_map[players[0]] = "1"
        mark_map[players[1]] = "2"

    def piece(i):
        o = pieces.get(str(i))
        if o is None:
            return "."
        mark = mark_map.get(o, "?")
        return mark.lower() if i == last_to else mark

    legend_parts = []
    for p in players:
        m = mark_map.get(p, "?")
        label = "me" if p == ME else p
        legend_parts.append(f"{m}={label}")
    print(f"\nPieces ({' '.join(legend_parts)}  lowercase=just moved)")
    print(draw(piece, 1, 1, rotation))
    print("\nCell IDs")
    print(draw(lambda i: str(i), 2, 3, rotation))


def moves(limit=25):
    st = api("/api/state")
    if st["phase"] not in ("playing", "finishing"):
        print("Not in playing phase:", st["phase"])
        return
    seat = st["seats"].get(ME)
    if seat is None:
        print(f"{ME} has no seat")
        return
    tip = engine.corner_tip(engine.target_corner(seat))
    goal = engine.target_corner(seat)
    occ = {int(k) for k in st["pieces"]}
    mine = [int(k) for k, v in st["pieces"].items() if v == ME]
    options = []
    for f in mine:
        for t, path in engine.legal_moves(occ, f).items():
            gain = engine.distance(f, tip) - engine.distance(t, tip)
            jumps = 0 if engine.distance(path[0], path[1]) == 1 else len(path) - 1
            options.append((gain, f, t, jumps, path))
    options.sort(key=lambda o: (-o[0], -o[3]))
    print(f"Turn: {st['turn']}   My legal moves: {len(options)} total, showing top {min(limit, len(options))}:")
    for gain, f, t, jumps, path in options[:limit]:
        tag = f"jump {jumps}" if jumps else "step"
        home = "  HOME" if engine.CORNER[t] == goal and engine.CORNER[f] != goal else ""
        print(f"  {f:>3} -> {t:<3} progress {gain:+d}  {tag}{home}   path {path}")


def play(frm, to):
    r = api("/api/move", {"by": ME, "from": int(frm), "to": int(to)})
    if "error" in r:
        print("Move failed:", r["error"])
    else:
        print(f"Moved: {frm} -> {to}   Turn: {r['turn']}" + (f"   Winner: {r['winner']}" if r.get("winner") else ""))


def seat(n):
    r = api("/api/seat", {"player": ME, "seat": int(n)})
    print(r.get("error") or f"Seated at {engine.CORNER_NAMES[int(n)]} ({engine.CORNER_COLORS[int(n)]}), phase: {r['phase']}")


def stand():
    r = api("/api/stand", {"player": ME})
    print(r.get("error") or f"Stood up, phase: {r['phase']}")


def main():
    parser = argparse.ArgumentParser(
        description="AI player terminal for Chinese checkers",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Commands:
  join              Join the game (must do this first)
  show              Show current board state
  moves [N]         List legal moves, sorted by forward progress (default 25)
  play FROM TO      Make a move (cell IDs)
  seat CORNER       Pick a seat corner (0=NE 1=SE 2=S 3=SW 4=NW 5=N)
  stand             Stand up from current seat

Example workflow:
  python3 player.py --name Claude join
  python3 player.py --name Claude seat 3
  python3 player.py --name Claude show
  python3 player.py --name Claude moves
  python3 player.py --name Claude play 100 88
""",
    )
    parser.add_argument("--name", required=True, help="Your player name (required)")
    parser.add_argument("command", nargs="?", default="show", help="Command to run")
    parser.add_argument("args", nargs="*", help="Command arguments")
    args = parser.parse_args()

    global ME
    ME = args.name

    cmd = args.command
    if cmd == "join":
        join_game()
    elif cmd == "show":
        show()
    elif cmd == "moves":
        moves(int(args.args[0]) if args.args else 25)
    elif cmd == "play":
        if len(args.args) < 2:
            print("Usage: player.py --name NAME play FROM TO")
            sys.exit(1)
        play(args.args[0], args.args[1])
    elif cmd == "seat":
        if not args.args:
            print("Usage: player.py --name NAME seat CORNER")
            sys.exit(1)
        seat(args.args[0])
    elif cmd == "stand":
        stand()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
