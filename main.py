"""Maya's blue bouquet: roses, cornflowers, morning glories, hydrangeas, delphinium and
forget-me-nots, lit from behind, with petals drifting down.

    python main.py             preview the website at http://127.0.0.1:8000
    python main.py --terminal  animate in the terminal
    python build.py            save the bouquet as a new version
"""
import functools
import math
import random
import shutil
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

COLS, ROWS = 215, 85
FPS = 12
FRAME_COUNT = 144          # one seamless turn every 12 seconds
TILT = 0.2
CAM_DIST = 7.5             # nearer camera means stronger depth
MESSAGE = "F O R   M A Y A"
TAU = math.tau
OUTLINE = 16               # a dark cell that separates a flower from the glow
SOLID = 256                # added to a colour when the cell needs a dark backing

# xterm-256 colours, each list running dark to light
ROYAL = [19, 20, 26, 27, 33, 39, 69, 75, 111, 153]
CORN = [19, 20, 21, 27, 33, 39, 69, 75, 111, 153]
SKY = [24, 25, 31, 32, 38, 39, 45, 81, 117, 159]
GLORY = [19, 20, 21, 27, 33, 63, 69, 105, 111, 189]
PERI = [61, 62, 63, 69, 75, 105, 111, 147, 153, 189]
INDIGO = [19, 20, 21, 26, 27, 33, 63, 69, 105, 111]
ICE = [67, 68, 74, 75, 110, 111, 117, 153, 189, 195]
LEAF = [23, 24, 30, 36, 37, 66, 72, 73, 108, 115]
PAPER = [25, 26, 32, 33, 39, 69, 75, 111, 117, 153]
RIBBON = [33, 39, 75, 75, 111, 111, 117, 153, 153, 189]
NAVY_C = [20, 21, 27, 33, 39]
WHITE_C = [117, 153, 189, 195, 231, 231]
PETAL_COLORS = [32, 33, 39, 75, 111, 117, 153, 189, 195, 231]
RAMP = ".:-=+*%@"


def norm(v):
    m = math.sqrt(sum(a * a for a in v)) or 1.0
    return tuple(a / m for a in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


LIGHT = norm((-0.45, 0.6, 0.66))


def pick(seq, b):
    return seq[int(min(0.999, max(0.0, b)) * len(seq))]


def clamp(v):
    return min(1.0, max(0.0, v))


def build_scene():
    rnd = random.Random(7)
    pts = []        # x, y, z, nx, ny, nz, palette, tone, two_sided, char
    flowers = []    # position, kind, (petals, centre), size, seed
    neck = (0.0, -0.6, 0.0)
    golden = math.pi * (3 - math.sqrt(5))

    def stem(a, b, n=90, tone=-0.15):
        d = norm(tuple(b[k] - a[k] for k in range(3)))
        for j in range(n):
            t = j / (n - 1)
            pts.append((*(a[k] + (b[k] - a[k]) * t for k in range(3)), d[0], 0.0, d[2],
                        LEAF, tone, True, None))

    def leaf(base, d, length, width):
        side = norm(cross(d, (0.0, 1.0, 0.0)))
        nrm = norm(cross(side, d))
        for ti in range(34):
            t = ti / 33
            for wi in range(-6, 7):
                w = wi / 6
                spread = width * math.sin(math.pi * t) * w
                curl = 0.03 * w * w
                p = tuple(base[k] + d[k] * length * t + side[k] * spread + nrm[k] * curl
                          for k in range(3))
                p = (p[0], p[1] - 0.12 * t * t, p[2])
                pts.append((*p, *nrm, LEAF, -0.25 if wi == 0 else 0.0, True, None))

    # Main blooms spread over a dome
    mix = ["rose"] * 11 + ["corn"] * 9 + ["glory"] * 8 + ["hydra"] * 4
    rnd.shuffle(mix)
    sizes = {"rose": 0.30, "corn": 0.28, "glory": 0.29, "hydra": 0.42}
    n = len(mix)
    for i, kind in enumerate(mix):
        el = math.asin(1 - 1.0 * (i + 0.5) / n)
        az = i * golden
        d = (math.cos(el) * math.cos(az), math.sin(el), math.cos(el) * math.sin(az))
        r = rnd.uniform(0.96, 1.06)
        pos = (d[0] * 1.45 * r, 0.05 + d[1] * 1.2 * r, d[2] * 1.45 * r)
        pals = {"rose": (rnd.choice([ROYAL, CORN]), None), "corn": (CORN, NAVY_C),
                "glory": (GLORY, WHITE_C), "hydra": (PERI, None)}[kind]
        flowers.append((pos, kind, pals, sizes[kind] * rnd.uniform(0.92, 1.08), rnd.uniform(0, TAU)))
        stem(pos, neck)

    # Delphinium spires: florets spiral up a curved stem
    for k, (az, tilt, length) in enumerate([(0.0, 0.0, 1.55), (0.6, 0.34, 1.3), (2.0, 0.38, 1.4),
                                            (3.4, 0.32, 1.25), (4.7, 0.36, 1.35)]):
        base = (0.3 * math.cos(az), 0.45, 0.3 * math.sin(az))
        axis = norm((tilt * math.cos(az), 1.0, tilt * math.sin(az)))
        u = norm(cross(axis, (1.0, 0.0, 0.2)))
        v = cross(axis, u)
        stem(neck, base, 40)
        count = 26
        for j in range(count):
            t = (j + 0.5) / count
            ang = j * golden * 1.3
            spread = 0.075 * (1 - 0.55 * t)
            c = tuple(base[m] + axis[m] * length * t + 0.07 * math.sin(3 * t + k) * u[m] for m in range(3))
            p = tuple(c[m] + spread * (math.cos(ang) * u[m] + math.sin(ang) * v[m]) for m in range(3))
            pal = ICE if t > 0.9 else rnd.choice([INDIGO, CORN, ROYAL])
            flowers.append((p, "floret", (pal, WHITE_C), 0.22 * (1 - 0.6 * t) + 0.045, rnd.uniform(0, TAU)))
            if j % 3 == 0:
                pts.append((*c, axis[0], axis[1], axis[2], LEAF, -0.1, True, None))
        stem(base, tuple(base[m] + axis[m] * length for m in range(3)), 70)

    # Forget-me-nots sprinkled on the surface
    for _ in range(64):
        az, el = rnd.uniform(0, TAU), math.asin(rnd.uniform(-0.25, 0.97))
        r = rnd.uniform(1.04, 1.16)
        pos = (1.45 * r * math.cos(el) * math.cos(az), 0.05 + 1.2 * r * math.sin(el),
               1.45 * r * math.cos(el) * math.sin(az))
        flowers.append((pos, "floret", (rnd.choice([SKY, SKY, ICE]), WHITE_C), rnd.uniform(0.08, 0.12),
                        rnd.uniform(0, TAU)))
        stem(pos, tuple(pos[k] * 0.55 for k in range(3)), 24)

    # Foliage: a collar round the base and leaves among the blooms
    for i in range(26):
        a = i * golden * 2
        c, s = math.cos(a), math.sin(a)
        lift = rnd.uniform(-0.25, 0.45)
        rad = rnd.uniform(0.85, 1.15)
        d = norm((c, rnd.uniform(-0.1, 0.45), s))
        leaf((rad * c * 0.7, lift, rad * s * 0.7), d, rnd.uniform(0.6, 0.85), 0.15)
    for i in range(30):
        a = i * golden + 0.7
        lift = rnd.uniform(0.0, 0.8)
        c, s = math.cos(a), math.sin(a)
        rad = 1.05 * math.cos(lift)
        leaf((rad * c, 0.05 + lift, rad * s), norm((c, rnd.uniform(0.0, 0.4), s)),
             rnd.uniform(0.4, 0.6), 0.11)

    # Dense dark foliage inside the dome, so no light leaks between the blooms
    for _ in range(7000):
        az, el = rnd.uniform(0, TAU), math.asin(rnd.uniform(-0.2, 1.0))
        rr = rnd.uniform(0.78, 1.12)
        x, y, z = (1.45 * rr * math.cos(el) * math.cos(az), 0.05 + 1.2 * rr * math.sin(el),
                   1.45 * rr * math.cos(el) * math.sin(az))
        pts.append((x, y, z, math.cos(az), 0.3, math.sin(az), LEAF, -0.45, True, None))

    # Frosted paper wrap with folds
    y0, y1, r0, r1 = -1.15, 0.0, 0.14, 1.05
    slope = (r1 - r0) / (y1 - y0)
    for i in range(120):
        t = i / 119
        r = r0 + (r1 - r0) * t
        for j in range(max(30, int(240 * r))):
            ph = (j + rnd.random()) / max(30, int(240 * r)) * TAU
            c, s = math.cos(ph), math.sin(ph)
            y = y0 + (y1 - y0) * t + (0.08 * math.sin(9 * ph) if t > 0.9 else 0)
            pts.append((r * c, y, r * s, *norm((c, -slope, s)), PAPER,
                        0.34 * (abs(math.sin(6 * ph)) - 0.6), False, None))
    for i in range(14):
        a = i / 14 * TAU
        for j in range(60):
            t = j / 59
            sp = 0.07 + 0.14 * t
            pts.append((sp * math.cos(a), y0 - 0.45 * t, sp * math.sin(a),
                        math.cos(a), 0.0, math.sin(a), LEAF, -0.1, True, None))

    by = -0.74
    br = r0 + slope * (by - y0) + 0.025
    for j in range(360):
        ph = j / 360 * TAU
        for k in range(-5, 6):
            pts.append((br * math.cos(ph), by + k * 0.012, br * math.sin(ph),
                        math.cos(ph), 0.0, math.sin(ph), RIBBON, 0.05, False, None))

    bow = []   # faces the viewer, so it is kept apart from the rotating points
    for side in (-1, 1):
        for j in range(140):
            a = j / 140 * TAU
            u = 0.5 + 0.5 * math.cos(a)
            for fill in (1.0, 0.86, 0.72):
                bow.append((side * 0.40 * u * fill, (0.12 * math.sin(a) + 0.07 * u) * fill, 0.62 + 0.15 * fill))
        for j in range(80):
            t = j / 79
            for k in range(-2, 3):
                bow.append((side * (0.24 * t + k * 0.016), -0.42 * t, 0.7))

    dew = []
    for _ in range(420):
        a, el = rnd.random() * TAU, rnd.uniform(0.05, 1.5)
        rr = rnd.uniform(0.96, 1.2)
        dew.append((1.45 * rr * math.cos(a) * math.cos(el), 0.05 + 1.2 * rr * math.sin(el),
                    1.45 * rr * math.sin(a) * math.cos(el), rnd.uniform(0, TAU)))

    # Petals: x, start height, falls per loop, sway, sway cycles, phase, depth, colour, tumble
    petals = []
    for _ in range(95):
        depth = rnd.uniform(-1, 1)
        petals.append((rnd.random(), rnd.random(), 2 if depth > 0.2 else 1, rnd.uniform(0.01, 0.04),
                       rnd.choice((1, 2, 3)), rnd.uniform(0, TAU), depth,
                       min(9, max(0, int((depth + 1) / 2 * 9 + rnd.uniform(-2, 2)))), rnd.choice((1, 2, 3))))
    motes = [(rnd.random(), rnd.random(), rnd.uniform(0, TAU), rnd.choice((1, 2, 3)), rnd.choice((1, 2)))
             for _ in range(130)]
    return pts, flowers, bow, (by, br), dew, petals, motes


def ray_char(ang):
    return "-\\|/"[int((ang % math.pi) / math.pi * 4 + 0.5) % 4]


def sprite(kind, pals, dx, dy, rot, dim):
    """One cell of a flower head; dx, dy run -1..1, down is positive. Returns (char, colour, lift)."""
    petals, centre = pals
    s = math.hypot(dx, dy)
    if s > 1.0:
        return None
    raw = math.atan2(dy, dx)
    ph = raw + rot
    light = -0.2 * dx - 0.26 * dy + dim + 0.3 + 0.4 * max(0.0, s - 0.7)

    if kind == "rose":
        if s > 0.9 + 0.08 * abs(math.cos(2.5 * ph)):
            return None
        if s < 0.12:
            return "@", pick(petals, 0.2 + dim), 0.09
        band = (s * 3.1 - ph / TAU + 0.12 * math.sin(3 * ph)) % 1.0
        if band < 0.24:
            return (")" if dx > 0.3 else "(" if dx < -0.3 else "~"), pick(petals, 0.12 + light), 0.06
        ch = "@" if s < 0.42 else "&" if s < 0.7 else "%"
        return ch, pick(petals, 0.4 + 0.55 * band + light), 0.08 - 0.04 * s

    if kind == "corn":
        if s < 0.18:
            return "@", pick(centre, 0.3 + dim), 0.1
        if s < 0.3:
            return "o", pick(centre, 0.9 + dim), 0.09
        if s > 0.55 + 0.45 * abs(math.cos(7 * ph)) ** 0.4:
            return None
        return ray_char(raw), pick(petals, 0.4 + 0.4 * s + 0.15 * math.cos(7 * ph) + light), 0.05

    if kind == "glory":
        if s > 0.88 + 0.1 * math.cos(5 * ph):
            return None
        if s < 0.1:
            return "@", 231, 0.1
        if s < 0.24:
            return "o", pick(centre, 0.7 + light), 0.09
        if abs(math.cos(2.5 * ph)) > 0.93:
            return ray_char(raw), pick(petals, 0.9 + light), 0.06
        return ("%" if s < 0.5 else "#" if s < 0.75 else "="), pick(petals, 0.72 - 0.5 * s + light), 0.05

    if kind == "floret":
        if s > 0.42 + 0.58 * abs(math.cos(2.5 * ph)) ** 0.7:
            return None
        if s < 0.3:
            return ("@" if s < 0.15 else "o"), pick(centre, 0.95), 0.1
        return ("#" if s < 0.65 else "*"), pick(petals, 0.55 + light), 0.05

    # hydrangea: a ball of tiny four-petal florets
    if s > 0.98:
        return None
    u, v = (dx * 0.5 + 0.5) * 5.0, (dy * 0.5 + 0.5) * 5.0
    row = int(v)
    u += 0.5 if row % 2 else 0.0
    col = int(u)
    fx, fy = u - col - 0.5, v - row - 0.5
    r = math.hypot(fx, fy)
    fid = (col * 7 + row * 13) % 5
    shade = light - 0.35 * s * s
    if r < 0.14:
        return "o", pick(petals, 0.95 + shade), 0.1
    if r < 0.5:
        return ("*" if r < 0.34 else "+"), pick(petals, 0.35 + 0.1 * fid + shade), 0.07
    return ".", pick(petals, 0.08 + shade * 0.5), 0.02


_GLOW = {}


def glow_layer(cols, rows, view):
    """White light behind the bouquet: a soft core plus rays, drawn as ASCII."""
    key = (cols, rows)
    if key not in _GLOW:
        cx, cy = cols / 2, view * 0.47
        chars = [[" "] * cols for _ in range(rows)]
        colors = [[0] * cols for _ in range(rows)]
        for r in range(view):
            for c in range(cols):
                dx, dy = (c - cx) / (cols * 0.36), (r - cy) / (view * 0.52)
                d2 = dx * dx + dy * dy
                ang = math.atan2((r - cy) * 2.0, c - cx)
                rays = sum(w * max(0.0, math.cos(n * ang + p)) ** 8
                           for n, p, w in ((9, 0.3, 0.16), (15, 1.7, 0.09), (23, 0.9, 0.05)))
                noise = ((c * 73856093) ^ (r * 19349663)) % 997 / 997 - 0.5
                inten = math.exp(-d2 * 1.6) * 1.05 + rays * math.exp(-d2 * 0.9) + 0.02 * math.exp(-d2 * 0.5)
                inten += 0.07 * noise * min(1.0, inten * 3)
                for limit, ch in ((0.08, " "), (0.2, "."), (0.38, "·"), (0.6, ":"), (0.8, "+")):
                    if inten < limit:
                        break
                else:
                    ch = "*"
                if ch != " ":
                    chars[r][c] = ch
                    colors[r][c] = min(255, 243 + int(min(1.0, inten) ** 1.1 * 13))
        _GLOW[key] = (chars, colors)
    chars, colors = _GLOW[key]
    return [row[:] for row in chars], [row[:] for row in colors]


def render(scene, loop, cols=COLS, rows=ROWS):
    """Draw one frame. loop runs 0..1 for one full turn and repeats seamlessly."""
    pts, flowers, bow, band, dew, petals, motes = scene
    view = rows - 3
    chars, colors = glow_layer(cols, rows, view)
    zbuf = [[-1e9] * cols for _ in range(rows)]
    scale = max(1.0, min(view / 3.85, cols / 8.0))
    cx, cy = cols / 2, view * 0.5
    ang = loop * TAU
    ca, sa = math.cos(ang), math.sin(ang)
    ct, st = math.cos(TILT), math.sin(TILT)

    def view_space(y, zr):
        yp = y - 0.3
        return yp * ct - zr * st, yp * st + zr * ct

    def screen(xr, yt, zt):
        f = CAM_DIST / (CAM_DIST - zt)
        return cx + xr * f * scale * 2.0, cy - yt * f * scale, f

    def project(x, y, z):
        xr, zr = x * ca - z * sa, x * sa + z * ca
        yt, zt = view_space(y, zr)
        col, row, _ = screen(xr, yt, zt)
        return int(col), int(row), zt

    def plot(col, row, z, ch, color):
        if 0 <= row < view and 0 <= col < cols and z > zbuf[row][col]:
            zbuf[row][col] = z
            chars[row][col] = ch
            colors[row][col] = color

    # A dark backing behind the dome, so the light shows only around the bouquet
    c0, r0, _ = project(0, 0.05, 0)
    rxd, ryd = 1.5 * scale * 2.0, 1.42 * scale
    for row in range(max(0, int(r0 - ryd) - 1), min(view, int(r0) + 1)):
        for col in range(max(0, int(c0 - rxd) - 1), min(cols, int(c0 + rxd) + 2)):
            if ((col - c0) / rxd) ** 2 + ((row - r0) / ryd) ** 2 <= 1.0:
                plot(col, row, -1.5, " ", OUTLINE)

    for x, y, phase, speed, cyc in motes:
        yy = (y - loop * cyc) % 1.0
        glow = math.sin(loop * TAU * speed * 2 + phase)
        if glow > 0.45:
            plot(int((x + 0.02 * math.sin(loop * TAU + phase)) * cols), int(yy * view), -45,
                 "*" if glow > 0.85 else "+", 231 if glow > 0.85 else 195)

    for x, y0, falls, sway, m, phase, depth, ci, tumble in petals:
        col = int((x + sway * math.sin(TAU * m * loop + phase) + 0.03 * math.sin(TAU * loop + phase)) * cols) % cols
        row = int(((y0 + falls * loop) % 1.0) * (view + 6)) - 3
        stage = int(((loop * tumble + phase / TAU) % 1.0) * 8)
        color = PETAL_COLORS[min(9, max(0, ci + (1 if stage in (0, 4) else 0)))]
        z = depth * 2.2
        if depth > 0.4:
            left, right = (("(", ")"), ("~", "~"), ("<", ">"), ("-", "-"), (")", "("), ("~", "~"), ("'", ","), ("`", "'"))[stage]
            plot(col, row, z, left, color)
            plot(col + 1, row, z, right, color)
        else:
            plot(col, row, z, ("·", ",", "'", "~", "-", "`", ".", "'")[stage], color)

    for x, y, z, nx, ny, nz, pal, tone, two_sided, override in pts:
        col, row, zt = project(x, y, z)
        nxr, nzr = nx * ca - nz * sa, nx * sa + nz * ca
        nyt, nzt = ny * ct - nzr * st, ny * st + nzr * ct
        dot = nxr * LIGHT[0] + nyt * LIGHT[1] + nzt * LIGHT[2]
        if two_sided and dot < 0:
            dot = -dot * 0.55
        b = (0.25 + 0.75 * max(0.0, dot) + tone) * (0.6 + 0.4 * clamp((zt + 1.6) / 3.2))
        plot(col, row, zt, override or pick(RAMP, b), pick(pal, b) + SOLID)

    for (x, y, z), kind, pals, size, seed in flowers:
        xr, zr = x * ca - z * sa, x * sa + z * ca
        yt, zt = view_space(y, zr)
        fx, fy, f = screen(xr, yt, zt)
        rx, ry = size * f * scale * 2.0, size * f * scale
        dim = -0.3 * (1 - clamp((zt + 1.5) / 3.0))
        rot = seed + 0.12 * math.sin(loop * TAU + seed)
        lift = zt + 0.16
        outline = size >= 0.15
        for row in range(int(fy - ry) - 1, int(fy + ry) + 2):
            dy = (row + 0.5 - fy) / ry
            for col in range(int(fx - rx) - 1, int(fx + rx) + 2):
                dx = (col + 0.5 - fx) / rx
                cell = sprite(kind, pals, dx, dy, rot, dim)
                if cell:
                    plot(col, row, lift + cell[2], cell[0], cell[1] + SOLID)
                elif outline and sprite(kind, pals, dx * 0.96, dy * 0.96, rot, dim):
                    plot(col, row, lift, " ", OUTLINE)

    for x, y, z, phase in dew:
        col, row, zt = project(x, y, z)
        if math.sin(loop * TAU * 4 + phase) > 0.65:
            plot(col, row, zt + 0.2, "*", 231 + SOLID)

    bow_y, radius = band
    for x, y, z in bow:
        yt, zt = view_space(bow_y + y, z + radius - 0.66)
        col, row, _ = screen(x, yt, zt)
        b = 0.62 - 0.5 * x + 0.9 * y
        plot(int(col), int(row), zt + 0.1, pick("*%#@", b), pick(RIBBON, b + 0.2) + SOLID)
    yt, zt = view_space(bow_y, radius + 0.2)
    col, row, _ = screen(0.0, yt, zt)
    for dr in (-1, 0, 1):
        for dc in range(-3, 4):
            if abs(dr) + abs(dc) < 4:
                plot(int(col) + dc, int(row) + dr, zt + 0.3, "@", 231 + SOLID)

    start = max(0, (cols - len(MESSAGE)) // 2)
    for i, ch in enumerate(MESSAGE[:cols]):
        chars[rows - 2][start + i] = ch
        colors[rows - 2][start + i] = (75, 111, 117, 153, 195, 153)[(i + int(loop * 72)) % 6]
    return chars, colors


def to_ansi(chars, colors):
    lines = []
    for rc, rcol in zip(chars, colors):
        last, parts = None, []
        for ch, color in zip(rc, rcol):
            if ch != " " and color != last:
                last = color
                parts.append(f"\033[38;5;{color & 255}m")
            parts.append(ch)
        lines.append("".join(parts))
    return "\033[H" + "\n".join(lines) + "\033[0m"


def serve():
    site = Path(__file__).resolve().parent / "site"
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(site))
    with ThreadingHTTPServer(("127.0.0.1", 8000), handler) as server:
        print("Bouquet is running at http://127.0.0.1:8000")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


def terminal_main():
    sys.stdout.reconfigure(encoding="utf-8")
    scene = build_scene()
    sys.stdout.write("\033[?25l\033[2J")
    start = time.perf_counter()
    try:
        while True:
            size = shutil.get_terminal_size((COLS + 1, ROWS + 1))
            loop = ((time.perf_counter() - start) * FPS / FRAME_COUNT) % 1.0
            sys.stdout.write(to_ansi(*render(scene, loop, max(20, size.columns - 1), max(12, size.lines - 1))))
            sys.stdout.flush()
            time.sleep(1 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[0m\033[?25h\033[2J\033[H")


if __name__ == "__main__":
    terminal_main() if "--terminal" in sys.argv else serve()
