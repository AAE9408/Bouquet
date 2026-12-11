"""Maya's bouquet: 50 blooms of sunflowers, daffodils, roses and tulips.

    python main.py             preview the website at http://127.0.0.1:8000
    python main.py --terminal  animate in the terminal
    python build.py            save today's bouquet as a version
"""
import functools
import math
import random
import shutil
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# 215 x 85 cells is 5x the area of the original 96 x 38, with 5x the blooms.
COLS, ROWS = 215, 85
FPS = 12
FRAME_COUNT = 144          # one full, seamless turn every 12 seconds
NUM_BLOOMS = 50
TILT = 0.30
CAM_DIST = 9.0
MESSAGE = "F O R   M A Y A"
TAU = math.tau

GREENS = [22, 28, 28, 34, 35, 71, 77, 114]
PAPER = [94, 137, 180, 187, 223, 230]
RIBBON = [89, 125, 161, 197, 204, 211]

SUN_PETALS = [136, 172, 178, 214, 220, 226]
SUN_CENTER = [52, 58, 94, 130, 136]
DAFFODILS = [  # (petals, trumpet)
    ([185, 227, 227, 228, 229, 230], [130, 166, 202, 208, 214]),
    ([187, 230, 255, 255, 231, 231], [136, 172, 178, 214, 220]),
]
ROSES = [
    [52, 88, 124, 160, 196, 203],
    [89, 125, 162, 205, 211, 218],
    [131, 167, 209, 216, 223, 224],
]
TULIPS = [
    [54, 91, 97, 134, 140, 183],
    [89, 126, 163, 199, 206, 213],
    [124, 160, 196, 202, 209, 216],
]


def norm(v):
    m = math.sqrt(sum(a * a for a in v)) or 1.0
    return tuple(a / m for a in v)


LIGHT = norm((-0.45, 0.6, 0.66))


def pick(seq, b):
    return seq[int(min(0.999, max(0.0, b)) * len(seq))]


def build_scene():
    rnd = random.Random(21)
    pts = []  # x, y, z, nx, ny, nz, palette, tone, two_sided, char

    # Flower heads, spread evenly over a dome.
    kinds = ["sunflower", "daffodil", "rose", "tulip"]
    golden = math.pi * (3 - math.sqrt(5))
    neck = (0.0, -0.55, 0.0)
    flowers = []
    counts = dict.fromkeys(kinds, 0)
    order = []
    while len(order) < NUM_BLOOMS:
        group = kinds[:]
        rnd.shuffle(group)
        order += group
    for i in range(NUM_BLOOMS):
        el = math.asin(1 - 1.02 * (i + 0.5) / NUM_BLOOMS)
        az = i * golden
        d = (math.cos(el) * math.cos(az), math.sin(el), math.cos(el) * math.sin(az))
        r = rnd.uniform(0.97, 1.05)
        pos = (d[0] * 1.55 * r, 0.12 + d[1] * 1.12 * r, d[2] * 1.55 * r)
        kind = order[i]
        n = counts[kind]
        counts[kind] += 1
        if kind == "sunflower":
            pals, size = (SUN_PETALS, SUN_CENTER), 0.29
        elif kind == "daffodil":
            pals, size = DAFFODILS[n % 2], 0.245
        elif kind == "rose":
            pals, size = (ROSES[n % 3], None), 0.225
        else:
            pals, size = (TULIPS[n % 3], None), 0.25
        flowers.append((pos, kind, pals, size, rnd.uniform(0, TAU)))
        for j in range(110):
            t = j / 109
            p = tuple(pos[k] + (neck[k] - pos[k]) * t for k in range(3))
            pts.append((*p, d[0], 0.0, d[2], GREENS, -0.15, True, None))

    # Leaves filling the gaps between blooms.
    for i in range(44):
        a = i * golden + 0.7
        lift = rnd.uniform(-0.05, 0.75)
        c, s = math.cos(a), math.sin(a)
        rad = 1.12 * math.cos(lift)
        base = (rad * c, 0.05 + lift, rad * s)
        d = norm((c, rnd.uniform(0.0, 0.45), s))
        side = (-s, 0.0, c)
        nrm = norm((-c * d[1], math.hypot(d[0], d[2]), -s * d[1]))
        length, width = rnd.uniform(0.45, 0.68), 0.13
        for ti in range(34):
            t = ti / 33
            for wi in range(-6, 7):
                w = wi / 6
                spread = width * math.sin(math.pi * t) * w
                p = (base[0] + d[0] * length * t + side[0] * spread,
                     base[1] + d[1] * length * t - 0.14 * t * t,
                     base[2] + d[2] * length * t + side[2] * spread)
                pts.append((*p, *nrm, GREENS, -0.25 if wi == 0 else 0.0, True, None))

    # Paper wrap.
    y0, y1, r0, r1 = -1.15, 0.0, 0.14, 1.05
    slope = (r1 - r0) / (y1 - y0)
    for i in range(120):
        t = i / 119
        r = r0 + (r1 - r0) * t
        count = max(30, int(240 * r))
        for j in range(count):
            ph = (j + rnd.random()) / count * TAU
            c, s = math.cos(ph), math.sin(ph)
            y = y0 + (y1 - y0) * t + (0.08 * math.sin(9 * ph) if t > 0.9 else 0)
            fold = 0.34 * (abs(math.sin(6 * ph)) - 0.6)
            pts.append((r * c, y, r * s, *norm((c, -slope, s)), PAPER, fold, False, None))

    # Stems below the wrap.
    for i in range(14):
        a = i / 14 * TAU
        for j in range(60):
            t = j / 59
            spread = 0.07 + 0.14 * t
            pts.append((spread * math.cos(a), y0 - 0.45 * t, spread * math.sin(a),
                        math.cos(a), 0.0, math.sin(a), GREENS, -0.1, True, None))

    # Ribbon band.
    by = -0.74
    br = r0 + slope * (by - y0) + 0.025
    for j in range(360):
        ph = j / 360 * TAU
        for k in range(-5, 6):
            pts.append((br * math.cos(ph), by + k * 0.012, br * math.sin(ph),
                        math.cos(ph), 0.0, math.sin(ph), RIBBON, 0.05, False, None))

    # The bow always faces the viewer, so it is kept apart from the rotating points.
    bow = []
    for side in (-1, 1):
        for j in range(140):
            a = j / 140 * TAU
            u = 0.5 + 0.5 * math.cos(a)
            for fill in (1.0, 0.86, 0.72):
                bow.append((side * 0.40 * u * fill, (0.12 * math.sin(a) + 0.07 * u) * fill,
                            0.62 + 0.15 * fill))
        for j in range(80):
            t = j / 79
            for k in range(-2, 3):
                bow.append((side * (0.24 * t + k * 0.016), -0.42 * t, 0.7))

    babies = []
    for _ in range(420):
        a, el = rnd.random() * TAU, rnd.uniform(0.05, 1.5)
        rr = rnd.uniform(0.96, 1.14)
        babies.append((1.55 * rr * math.cos(a) * math.cos(el), 0.12 + 1.12 * rr * math.sin(el),
                       1.55 * rr * math.sin(a) * math.cos(el), rnd.uniform(0, TAU)))

    hearts = [(rnd.random(), rnd.random(), rnd.choice((1, 1, 2)), rnd.uniform(0, TAU),
               rnd.choice((161, 197, 204, 205, 211, 218))) for _ in range(46)]
    fireflies = [(rnd.random(), rnd.random(), rnd.uniform(0, TAU), rnd.choice((1, 2, 3)))
                 for _ in range(110)]
    return pts, flowers, bow, (by, br), babies, hearts, fireflies


def sprite(kind, pals, dx, dy, rot, dim):
    """One cell of a flower head. dx, dy run -1..1 (down is +). Returns (char, color, lift)."""
    petals, center = pals
    s = math.hypot(dx, dy)
    ph = math.atan2(dy, dx) + rot
    light = -0.2 * dx - 0.26 * dy + dim

    if kind == "sunflower":
        if s < 0.43:
            b = 0.5 + light * 0.8
            if s > 0.35:
                return "%", pick(center, b + 0.35), 0.07
            seed = math.sin(26 * s + 7 * ph) * math.sin(26 * s - 7 * ph)
            return ("@" if seed > 0.12 else ":" if seed < -0.12 else "o"), \
                pick(center, b + 0.3 * seed), 0.07
        wave = abs(math.cos(8 * ph))
        front, back = 0.5 + 0.5 * wave ** 0.55, 0.5 + 0.46 * abs(math.sin(8 * ph)) ** 0.55
        if s <= front:
            ch = "=" if wave > 0.97 else "#" if s < 0.72 else "*"
            return ch, pick(petals, 0.78 + light - (0.2 if wave < 0.5 else 0)), 0.04
        if s <= back:
            return "+", pick(petals, 0.28 + light), 0.02
        return None

    if kind == "daffodil":
        if s < 0.44:
            rim = 0.37 + 0.05 * math.cos(14 * ph)
            if s > rim - 0.1:
                return "@" if s <= rim + 0.02 else "&", pick(center, 0.8 + light), 0.09
            if s < 0.13:
                return "i", 220, 0.1
            return ":", pick(center, 0.3 + light), 0.08
        wave = abs(math.cos(3 * ph))
        if s > 0.5 + 0.5 * wave ** 0.4:
            return None
        if wave < 0.35:
            return ".", pick(petals, 0.1 + light), 0.03
        ch = "|" if wave > 0.985 else "=" if s < 0.62 else "*" if s < 0.82 else "+"
        return ch, pick(petals, 0.68 + light + (0.2 if math.sin(3 * ph) > 0 else 0)), 0.04

    if kind == "rose":
        if s > 0.9 + 0.08 * abs(math.cos(2.5 * ph)):
            return None
        if s < 0.12:
            return "@", pick(petals, 0.25 + dim), 0.09
        band = (s * 3.1 - ph / TAU * 1.0 + 0.12 * math.sin(3 * ph)) % 1.0
        if band < 0.24:
            ch = ")" if dx > 0.3 else "(" if dx < -0.3 else "~"
            return ch, pick(petals, 0.12 + light), 0.06
        ch = "@" if s < 0.42 else "&" if s < 0.7 else "%"
        return ch, pick(petals, 0.42 + 0.55 * band + light), 0.08 - 0.04 * s

    # Tulip: a cup with three pointed tips.
    v = (1 - dy) / 2
    if not 0 <= v <= 1:
        return None
    hw = 0.76 * math.sin(math.pi * 0.5 * min(1.0, v * 1.5 + 0.08))
    if abs(dx) > hw:
        return None
    xn = dx / hw
    if v > 0.66 + 0.34 * math.cos(1.5 * math.pi * xn) ** 2:
        return None
    middle = abs(xn) < 0.45 * min(1.0, (1.08 - v) * 1.7)
    edge = abs(abs(xn) - 0.45 * min(1.0, (1.08 - v) * 1.7)) < 0.09 and v > 0.22
    if edge:
        return "|", pick(petals, 0.18 + light), 0.06
    ch = "V" if v > 0.82 else "W" if middle else "#" if xn < 0 else "%"
    return ch, pick(petals, (0.74 if middle else 0.48) - 0.18 * xn + 0.15 * v + dim), 0.07


def render(scene, loop, cols=COLS, rows=ROWS):
    """Draw one frame. loop runs 0..1 for one full turn and repeats seamlessly."""
    pts, flowers, bow, band, babies, hearts, fireflies = scene
    chars = [[" "] * cols for _ in range(rows)]
    colors = [[0] * cols for _ in range(rows)]
    zbuf = [[-1e9] * cols for _ in range(rows)]
    view = rows - 3
    # World extents: about 3.9 wide, y from -1.62 to 1.55.
    scale = max(1.0, min(view / 3.12, cols / 7.9))
    cx, cy = cols / 2, view * 0.52
    ang = loop * TAU
    ca, sa = math.cos(ang), math.sin(ang)
    ct, st = math.cos(TILT), math.sin(TILT)

    def view_space(yt_in, zr):
        yp = yt_in + 0.03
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

    for i in range(200):
        phase = i / 200 * TAU + loop * TAU / 20
        bright = math.sin(loop * TAU * 4 + i * 0.73) > 0.55
        plot(int(cx + math.cos(phase) * cols * 0.47), int(cy + math.sin(phase) * view * 0.48),
             -80, "+" if bright else "·", 225 if bright else 175)
    for x, y, speed, phase, color in hearts:
        col = int((x + 0.012 * math.sin(loop * TAU * 2 + phase)) * cols) % cols
        plot(col, int(((y - loop * speed) % 1.0) * view), -50, "♥", color)
    for x, y, phase, speed in fireflies:
        glow = math.sin(loop * TAU * speed * 3 + phase)
        if glow > 0.6:
            plot(int(x * cols), int(y * view), -45, "*" if glow > 0.9 else "+", 220)

    for x, y, z, nx, ny, nz, pal, tone, two_sided, override in pts:
        col, row, zt = project(x, y, z)
        nxr, nzr = nx * ca - nz * sa, nx * sa + nz * ca
        nyt, nzt = ny * ct - nzr * st, ny * st + nzr * ct
        dot = nxr * LIGHT[0] + nyt * LIGHT[1] + nzt * LIGHT[2]
        if two_sided and dot < 0:
            dot = -dot * 0.55
        b = 0.25 + 0.75 * max(0.0, dot) + tone
        plot(col, row, zt, override or pick(".:-=+*%@", b), pick(pal, b))

    for (x, y, z), kind, pals, size, seed in flowers:
        xr, zr = x * ca - z * sa, x * sa + z * ca
        yt, zt = view_space(y, zr)
        fx, fy, f = screen(xr, yt, zt)
        rx, ry = size * f * scale * 2.0, size * f * scale
        dim = -0.34 * (1 - min(1.0, max(0.0, (zt + 1.2) / 2.4)))
        rot = seed + 0.12 * math.sin(loop * TAU + seed)
        lift = zt + 0.16
        for row in range(int(fy - ry) - 1, int(fy + ry) + 2):
            dy = (row + 0.5 - fy) / ry
            for col in range(int(fx - rx) - 1, int(fx + rx) + 2):
                cell = sprite(kind, pals, (col + 0.5 - fx) / rx, dy, rot, dim)
                if cell:
                    plot(col, row, lift + cell[2], cell[0], cell[1])
                elif sprite(kind, pals, (col + 0.5 - fx) / rx * 0.87, dy * 0.87, rot, dim):
                    plot(col, row, lift, " ", 0)  # dark outline keeps neighbours distinct

    for x, y, z, phase in babies:
        col, row, zt = project(x, y, z)
        star = math.sin(loop * TAU * 4 + phase) > 0.6
        plot(col, row, zt + 0.02, "*" if star else "·", 231 if star else 254)

    bow_y, radius = band
    for x, y, z in bow:
        z += radius - 0.66
        yt, zt = view_space(bow_y + y, z)
        col, row, _ = screen(x, yt, zt)
        b = 0.62 - 0.5 * x + 0.9 * y
        plot(int(col), int(row), zt + 0.1, pick("*%#@", b), pick(RIBBON, b))
    yt, zt = view_space(bow_y, radius + 0.2)
    col, row, _ = screen(0.0, yt, zt)
    for dr in (-1, 0, 1):
        for dc in range(-3, 4):
            if abs(dr) + abs(dc) < 4:
                plot(int(col) + dc, int(row) + dr, zt + 0.3, "@", 197)

    start = max(0, (cols - len(MESSAGE)) // 2)
    for i, ch in enumerate(MESSAGE[:cols]):
        chars[rows - 2][start + i] = ch
        colors[rows - 2][start + i] = (205, 211, 218, 225, 218, 211)[(i + int(loop * 72)) % 6]
    return chars, colors


def to_ansi(chars, colors):
    lines = []
    for rc, rcol in zip(chars, colors):
        last, parts = None, []
        for ch, color in zip(rc, rcol):
            if ch != " " and color != last:
                last = color
                parts.append(f"\033[38;5;{color}m")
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
            frame = render(scene, loop, max(20, size.columns - 1), max(12, size.lines - 1))
            sys.stdout.write(to_ansi(*frame))
            sys.stdout.flush()
            time.sleep(1 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[0m\033[?25h\033[2J\033[H")


if __name__ == "__main__":
    terminal_main() if "--terminal" in sys.argv else serve()
