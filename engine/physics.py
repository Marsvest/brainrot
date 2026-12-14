# Физика: порция src/engine/physics.js. Шарики — dict {x,y,vx,vy,r}, как в JS.
import math

TAU = math.pi * 2
DEG = math.pi / 180

def mod(a, n):
    return (a % n + n) % n

def collide_circle_point(b, qx, qy, rad, svx=0, svy=0, e=1, solid=True):
    """Столкновение шарика b с кругом (qx,qy,rad). Возвращает силу удара (>=0) или -1."""
    dx = b['x'] - qx; dy = b['y'] - qy
    d2 = dx * dx + dy * dy; R = b['r'] + rad
    if d2 >= R * R:
        return -1
    if not solid:
        return 0
    d = math.sqrt(d2) or 1e-6
    nx = dx / d; ny = dy / d
    b['x'] = qx + nx * R; b['y'] = qy + ny * R
    rvx = b['vx'] - svx; rvy = b['vy'] - svy
    vn = rvx * nx + rvy * ny
    if vn < 0:
        b['vx'] -= (1 + e) * vn * nx
        b['vy'] -= (1 + e) * vn * ny
        return -vn
    return 0

def nearest_on_arc(px, py, cx, cy, R, a0, span, out):
    a = math.atan2(py - cy, px - cx)
    rel = mod(a - a0, TAU)
    ang = a if rel <= span else (a0 + span if rel - span < TAU - rel else a0)
    out[0] = cx + R * math.cos(ang)
    out[1] = cy + R * math.sin(ang)
    return out

_TMP = [0.0, 0.0]

def collide_arc(b, cx, cy, R, half, a0, span, omega=0, e=1, solid=True):
    """Столкновение с дугой толщиной 2*half (скруглённые концы), вращающейся с угловой скоростью omega."""
    if span <= 0:
        return -1
    nearest_on_arc(b['x'], b['y'], cx, cy, R, a0, span, _TMP)
    qx, qy = _TMP
    return collide_circle_point(b, qx, qy, half, -omega * (qy - cy), omega * (qx - cx), e, solid)

def collide_segment(b, x1, y1, x2, y2, half, e=1):
    dx = x2 - x1; dy = y2 - y1
    L2 = dx * dx + dy * dy or 1e-6
    t = ((b['x'] - x1) * dx + (b['y'] - y1) * dy) / L2
    t = 0 if t < 0 else (1 if t > 1 else t)
    return collide_circle_point(b, x1 + dx * t, y1 + dy * t, half, 0, 0, e)

def contain_in_circle(b, cx, cy, R, e=1):
    """Шарик внутри круглой стенки радиуса R."""
    dx = b['x'] - cx; dy = b['y'] - cy
    d = math.hypot(dx, dy); lim = R - b['r']
    if d <= lim:
        return -1
    nx = dx / d; ny = dy / d
    b['x'] = cx + nx * lim; b['y'] = cy + ny * lim
    vn = b['vx'] * nx + b['vy'] * ny
    if vn > 0:
        b['vx'] -= (1 + e) * vn * nx
        b['vy'] -= (1 + e) * vn * ny
        return vn
    return 0

def clamp_speed(b, mn, mx):
    s = math.hypot(b['vx'], b['vy'])
    if s < 1e-6:
        b['vx'] = mn
        return
    if s < mn:
        b['vx'] *= mn / s; b['vy'] *= mn / s
    elif s > mx:
        b['vx'] *= mx / s; b['vy'] *= mx / s

def set_speed(b, v):
    s = math.hypot(b['vx'], b['vy']) or 1
    b['vx'] *= v / s; b['vy'] *= v / s

def collide_all(arr, maxR, e=0.9, on_hit=None):
    """Попарные столкновения шариков через пространственную сетку."""
    n = len(arr)
    if n < 2:
        return
    cs = maxR * 2 + 1
    cells = {}
    for i, b in enumerate(arr):
        k = (int(b['x'] / cs) + 1000) * 4096 + (int(b['y'] / cs) + 1000)
        cells.setdefault(k, []).append(i)
    for i, a in enumerate(arr):
        gx = int(a['x'] / cs) + 1000; gy = int(a['y'] / cs) + 1000
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                cell = cells.get((gx + ox) * 4096 + gy + oy)
                if not cell:
                    continue
                for j in cell:
                    if j <= i:
                        continue
                    b = arr[j]
                    dx = b['x'] - a['x']; dy = b['y'] - a['y']; R = a['r'] + b['r']
                    d2 = dx * dx + dy * dy
                    if d2 >= R * R or d2 == 0:
                        continue
                    d = math.sqrt(d2); nx = dx / d; ny = dy / d; ov = (R - d) / 2
                    a['x'] -= nx * ov; a['y'] -= ny * ov; b['x'] += nx * ov; b['y'] += ny * ov
                    vn = (b['vx'] - a['vx']) * nx + (b['vy'] - a['vy']) * ny
                    if vn < 0:
                        j2 = (-(1 + e) * vn) / 2
                        a['vx'] -= j2 * nx; a['vy'] -= j2 * ny; b['vx'] += j2 * nx; b['vy'] += j2 * ny
                        if on_hit:
                            on_hit(a, b, -vn)

def ray_circle(ox, oy, dx, dy, cx, cy, R):
    """Пересечение луча (o + t*d, |d|=1) с окружностью. Возвращает [t1,t2] или None."""
    fx = ox - cx; fy = oy - cy
    b = fx * dx + fy * dy; c = fx * fx + fy * fy - R * R
    disc = b * b - c
    if disc < 0:
        return None
    s = math.sqrt(disc)
    return [-b - s, -b + s]

def nearest_on_segment(px, py, x1, y1, x2, y2, out):
    dx = x2 - x1; dy = y2 - y1
    L2 = dx * dx + dy * dy or 1e-6
    t = ((px - x1) * dx + (py - y1) * dy) / L2
    t = 0 if t < 0 else (1 if t > 1 else t)
    out[0] = x1 + dx * t; out[1] = y1 + dy * t
    return out

_TMPS = [0.0, 0.0]

def collide_rot_segment(b, x1, y1, x2, y2, half, cx, cy, omega, e=1):
    """Столкновение с отрезком, вращающимся вокруг (cx,cy) с угловой скоростью omega."""
    nearest_on_segment(b['x'], b['y'], x1, y1, x2, y2, _TMPS)
    qx, qy = _TMPS
    return collide_circle_point(b, qx, qy, half, -omega * (qy - cy), omega * (qx - cx), e)
