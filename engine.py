"""跳棋规则大脑：棋盘几何、走法、胜负。网页和 AI 玩家都靠它，规则只写这一份。

坐标用"立方坐标"(x, y, z)，三个数加起来永远是 0，三角网格上算邻居和跳跃最方便。
六角星 = 两个大三角形叠在一起，一共 121 个孔。
"""
from collections import deque

DIRS = [(1, -1, 0), (1, 0, -1), (0, 1, -1), (-1, 1, 0), (-1, 0, 1), (0, -1, 1)]

# 六个角，按顺时针：0 右上、1 右下、2 正下、3 左下、4 左上、5 正上。对面 = (i + 3) % 6
CORNER_NAMES = ["右上", "右下", "正下", "左下", "左上", "正上"]
CORNER_COLORS = ["樱粉", "薄荷绿", "淡紫", "奶油黄", "奶橙", "冰蓝"]


def _in_star(x, y, z):
    return (x >= -4 and y >= -4 and z >= -4) or (x <= 4 and y <= 4 and z <= 4)


def _corner_of(x, y, z):
    if x > 4:
        return 0
    if z < -4:
        return 1
    if y > 4:
        return 2
    if x < -4:
        return 3
    if z > 4:
        return 4
    if y < -4:
        return 5
    return None


# 所有孔，按"从上到下、从左到右"编号 0..120
POINTS = []
for _y in range(-8, 9):
    for _x in range(-8, 9):
        _z = -_x - _y
        if -8 <= _z <= 8 and _in_star(_x, _y, _z):
            POINTS.append((_x, _y, _z))
ID_OF = {p: i for i, p in enumerate(POINTS)}
CORNER = [_corner_of(*p) for p in POINTS]
CORNER_POINTS = {c: [i for i, cc in enumerate(CORNER) if cc == c] for c in range(6)}

assert len(POINTS) == 121
assert all(len(CORNER_POINTS[c]) == 10 for c in range(6))


def _add(p, d, k=1):
    return (p[0] + d[0] * k, p[1] + d[1] * k, p[2] + d[2] * k)


def target_corner(seat):
    return (seat + 3) % 6


def corner_tip(c):
    """角的尖尖那个孔（离中心最远的点）。"""
    return max(CORNER_POINTS[c], key=lambda i: sum(abs(v) for v in POINTS[i]))


def distance(a, b):
    pa, pb = POINTS[a], POINTS[b]
    return (abs(pa[0] - pb[0]) + abs(pa[1] - pb[1]) + abs(pa[2] - pb[2])) // 2


def legal_moves(occupied, frm):
    """这颗棋能去哪。返回 {落点id: 路径[起点, ..., 落点]}。

    occupied: 有棋子的孔 id 集合（包括 frm 自己）。
    规则：走一格到相邻空位（走完就停）；或者跳过一颗相邻棋子落到正对面空位，可以连跳。
    """
    occ = set(occupied) - {frm}
    start = POINTS[frm]
    result = {}

    for d in DIRS:
        n = _add(start, d)
        if n in ID_OF and ID_OF[n] not in occ:
            result[ID_OF[n]] = [frm, ID_OF[n]]

    parent = {frm: None}
    q = deque([frm])
    while q:
        cur = q.popleft()
        c = POINTS[cur]
        for d in DIRS:
            mid = _add(c, d)
            land = _add(c, d, 2)
            if mid in ID_OF and land in ID_OF:
                mid_id, land_id = ID_OF[mid], ID_OF[land]
                if mid_id in occ and land_id not in occ and land_id not in parent:
                    parent[land_id] = cur
                    q.append(land_id)

    for k in parent:
        if k == frm or k in result:
            continue
        path = []
        node = k
        while node is not None:
            path.append(node)
            node = parent[node]
        result[k] = list(reversed(path))
    return result


def initial_pieces(seats):
    """seats: {"player1": 角, "player2": 角} → {孔id(字符串): 主人}"""
    pieces = {}
    for owner, seat in seats.items():
        for i in CORNER_POINTS[seat]:
            pieces[str(i)] = owner
    return pieces


def winner(pieces, seats):
    for owner, seat in seats.items():
        mine = [int(k) for k, v in pieces.items() if v == owner]
        goal = target_corner(seat)
        if len(mine) == 10 and all(CORNER[i] == goal for i in mine):
            return owner
    return None


def board_json():
    return {
        "points": [
            {"id": i, "x": p[0], "y": p[1], "z": p[2], "corner": CORNER[i]}
            for i, p in enumerate(POINTS)
        ],
        "corner_names": CORNER_NAMES,
        "corner_colors": CORNER_COLORS,
    }
