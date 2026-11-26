"""跳棋服务端：管着唯一的一块棋盘。网页和 AI 玩家都找它看棋、落子，所以两边看到的永远一样。

启动：python3 server.py   然后打开 http://localhost:8765
"""
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import engine

PORT = 8765
ROOT = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(ROOT, "state.json")
LOCK = threading.Lock()


def new_state():
    return {
        "version": 1,
        # waiting_players 等报名 / setup player1 选座 / waiting_second_seat 等 player2 挑座
        # ready 等开局 / playing 下棋中 / finishing 已分胜负、落后的慢慢走完 / over 两边都到家
        "phase": "waiting_players",
        "players": [],          # 按报名顺序，最多 2 人
        "seats": {},            # {name: corner}
        "pieces": {},
        "turn": None,
        "last_move": None,
        "winner": None,
        "move_count": 0,
        "counts": {},           # {name: steps}
        "score": {},            # {name: wins}  跨局保留
    }


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            st = json.load(f)
        if "players" not in st:
            st["players"] = []
        return st
    return new_state()


STATE = load_state()


def save_state():
    STATE["version"] += 1
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(STATE, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE_FILE)


def opponent(name):
    """返回对手的名字。"""
    p = STATE["players"]
    return p[1] if name == p[0] else p[0]


SEATING = ("setup", "waiting_second_seat", "ready")


def update_phase():
    p = STATE["players"]
    if len(p) < 2:
        STATE["phase"] = "waiting_players"
        return
    if p[0] not in STATE["seats"]:
        STATE["phase"] = "setup"
    elif p[1] not in STATE["seats"]:
        STATE["phase"] = "waiting_second_seat"
    else:
        STATE["phase"] = "ready"


def do_join(body):
    name = str(body.get("name", "")).strip()
    if not name:
        return 400, {"error": "请提供玩家名字"}
    if name in STATE["players"]:
        return 200, STATE           # 幂等：重复报名不报错
    if len(STATE["players"]) >= 2:
        return 400, {"error": "已经满员了，等这局结束再来"}
    STATE["players"].append(name)
    STATE["counts"].setdefault(name, 0)
    STATE["score"].setdefault(name, 0)
    if len(STATE["players"]) == 2:
        STATE["phase"] = "setup"
    save_state()
    return 200, STATE


def do_seat(body):
    player, seat = body.get("player"), body.get("seat")
    if STATE["phase"] not in SEATING:
        return 400, {"error": "已经开局了，要换座位请先重新开局"}
    if player not in STATE["players"]:
        return 400, {"error": "未知的玩家，请先报名 /api/join"}
    if not isinstance(seat, int) or not 0 <= seat <= 5:
        return 400, {"error": "座位要是 0 到 5 的角"}
    p1, p2 = STATE["players"]
    if player == p2 and p1 not in STATE["seats"]:
        return 400, {"error": f"{p1} 还没坐下，等对方先挑"}
    if player in STATE["seats"]:
        return 400, {"error": "已经坐着了，想换先站起来"}
    other = opponent(player)
    if STATE["seats"].get(other) == seat:
        return 400, {"error": "这个角已经有人坐了"}
    STATE["seats"][player] = seat
    update_phase()
    save_state()
    return 200, STATE


def do_stand(body):
    player = body.get("player")
    if STATE["phase"] not in SEATING:
        return 400, {"error": "已经开局了，要换座位请先重新开局"}
    if player not in STATE["players"]:
        return 400, {"error": "未知的玩家"}
    if player not in STATE["seats"]:
        return 200, STATE
    del STATE["seats"][player]
    update_phase()
    save_state()
    return 200, STATE


def do_start():
    if STATE["phase"] != "ready":
        return 400, {"error": "两个人都坐好才能开局"}
    STATE["pieces"] = engine.initial_pieces(STATE["seats"])
    STATE["phase"] = "playing"
    STATE["turn"] = STATE["players"][0]     # player1 先手
    STATE["last_move"] = None
    STATE["winner"] = None
    STATE["move_count"] = 0
    for p in STATE["players"]:
        STATE["counts"][p] = 0
    save_state()
    return 200, STATE


def all_home(owner):
    """这个人的 10 颗是不是都进了目标角。"""
    seat = STATE["seats"].get(owner)
    if seat is None:
        return False
    goal = engine.target_corner(seat)
    mine = [int(k) for k, v in STATE["pieces"].items() if v == owner]
    return len(mine) == 10 and all(engine.CORNER[i] == goal for i in mine)


def do_move(body):
    by, frm, to = body.get("by"), body.get("from"), body.get("to")
    if STATE["phase"] not in ("playing", "finishing"):
        return 400, {"error": "现在不在下棋阶段"}
    if by != STATE["turn"]:
        return 400, {"error": f"现在轮到 {STATE['turn']}"}
    if STATE["pieces"].get(str(frm)) != by:
        return 400, {"error": "这颗不是你的棋子"}
    occ = {int(k) for k in STATE["pieces"]}
    moves = engine.legal_moves(occ, int(frm))
    if int(to) not in moves:
        return 400, {"error": "这一步不合规则"}
    del STATE["pieces"][str(frm)]
    STATE["pieces"][str(to)] = by
    STATE["last_move"] = {"by": by, "path": moves[int(to)]}
    STATE["move_count"] += 1
    STATE["counts"][by] += 1
    if STATE["phase"] == "playing":
        w = engine.winner(STATE["pieces"], STATE["seats"])
        if w:
            STATE["winner"] = w
            STATE["score"][w] += 1
            STATE["phase"] = "finishing"
            STATE["turn"] = opponent(w)
        else:
            STATE["turn"] = opponent(by)
    else:
        # finishing：一直是落后方在走，走到家才真的收场
        if all_home(by):
            STATE["phase"] = "over"
    save_state()
    return 200, STATE


def do_continue():
    """已经 over 的棋局，落后方还没走完的话，解锁回 finishing 继续走。"""
    if STATE["phase"] != "over":
        return 400, {"error": "这盘还没收场，不用解锁"}
    if not STATE.get("winner"):
        return 400, {"error": "这盘还没分出胜负，没有要补走的人"}
    behind = opponent(STATE["winner"])
    if all_home(behind):
        return 400, {"error": "两边都到家啦，这盘真的下完了"}
    STATE["phase"] = "finishing"
    STATE["turn"] = behind
    save_state()
    return 200, STATE


def do_reset():
    global STATE
    version = STATE["version"]
    score = dict(STATE.get("score", {}))
    players = list(STATE.get("players", []))
    STATE = new_state()
    STATE["version"] = version
    STATE["score"] = score
    STATE["players"] = players
    for p in players:
        STATE["counts"].setdefault(p, 0)
        STATE["score"].setdefault(p, 0)
    if len(players) >= 2:
        STATE["phase"] = "setup"
    save_state()
    return 200, STATE


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def log_message(self, *args):
        pass

    def _send(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/api/board":
            return self._send(200, engine.board_json())
        if url.path == "/api/state":
            with LOCK:
                return self._send(200, STATE)
        if url.path == "/api/moves":
            q = parse_qs(url.query)
            try:
                frm = int(q["from"][0])
            except (KeyError, ValueError):
                return self._send(400, {"error": "要告诉我是哪颗棋子"})
            with LOCK:
                occ = {int(k) for k in STATE["pieces"]}
                if str(frm) not in STATE["pieces"]:
                    return self._send(200, {"to": {}})
                moves = engine.legal_moves(occ, frm)
            return self._send(200, {"to": {str(k): v for k, v in moves.items()}})
        return super().do_GET()

    def do_POST(self):
        url = urlparse(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "看不懂这个请求"})
        with LOCK:
            if url.path == "/api/join":
                code, obj = do_join(body)
            elif url.path == "/api/seat":
                code, obj = do_seat(body)
            elif url.path == "/api/stand":
                code, obj = do_stand(body)
            elif url.path == "/api/start":
                code, obj = do_start()
            elif url.path == "/api/move":
                code, obj = do_move(body)
            elif url.path == "/api/continue":
                code, obj = do_continue()
            elif url.path == "/api/reset":
                code, obj = do_reset()
            else:
                code, obj = 404, {"error": "没有这个接口"}
        return self._send(code, obj)


if __name__ == "__main__":
    print(f"Checkers server running: http://localhost:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
