# Точное покрытие фигур — антиалиасинг как в canvas. Вместо суперсэмплинга жёстких краёв
# развёртка строками: по x — точная площадь пересечения, по y — K подстрок на пиксель
# (вертикальная точность 1/K ≈ 4 уровня из 255). Координаты — device-пиксели: пиксель (i, j)
# занимает [j, j+1] × [i, i+1]. Функции возвращают (y0, x0, cov) — cov float32 [R×C] в [0, 1].
import math
import numpy as np

K = 32  # подстрок на строку пикселя: середина подстроки даёт точный x, ошибка O(1/K²) — заметна лишь в строках-касательных
BIG = 1e9


def _ys(ymin, ymax):
    y0 = math.floor(ymin)
    rows = max(0, math.ceil(ymax) - y0)
    return y0, rows, y0 + (np.arange(rows * K) + 0.5) / K


def _sweep(y0, rows, c, s):
    """Подстроки развернуть в покрытие: c (T, M) — точки перехода, справа от перехода вклад s (T, M)."""
    valid = s != 0
    xs, ss = c[valid], s[valid]
    if xs.size == 0:
        return None
    x0 = int(np.floor(xs.min()))
    cols = int(np.ceil(xs.max())) - x0
    li = np.broadcast_to(np.repeat(np.arange(rows), K)[:, None], c.shape)[valid]
    b = np.clip(np.floor(xs).astype(np.int64) - x0, -1, cols) + 1
    n = rows * (cols + 2)
    row_of = li * (cols + 2)
    # столбец col покрыт переходами слева от него целиком (floor(c) < col) и на 1 − frac своим столбцом:
    # cov[col] = Σ_{b ≤ col} H[b] − G[col], где G — знаки × frac в своём столбце
    H = np.bincount(row_of + b, weights=ss, minlength=n).reshape(rows, cols + 2)
    G = np.bincount(row_of + b, weights=ss * (xs - np.floor(xs)), minlength=n).reshape(rows, cols + 2)
    return y0, x0, ((np.cumsum(H, axis=1)[:, 1:-1] - G[:, 1:-1]) / K).astype(np.float32)


def disc(cx, cy, r):
    if r <= 0:
        return None
    y0, rows, y = _ys(cy - r, cy + r)
    q = r * r - (y - cy) ** 2
    ok = q > 0
    w = np.sqrt(np.where(ok, q, 0.0))
    o = ok.astype(np.float64)
    return _sweep(y0, rows, np.stack([cx - w, cx + w], 1), np.stack([o, -o], 1))


def ellipse(cx, cy, rx, ry, rot=0.0):
    """Эллипс с полуосями rx, ry, повёрнутый на rot: на подстроке — корни квадратного уравнения по x."""
    if rx <= 0 or ry <= 0:
        return None
    ca, sa = math.cos(rot), math.sin(rot)
    A = (ca / rx) ** 2 + (sa / ry) ** 2
    B1 = ca * sa * (1 / rx ** 2 - 1 / ry ** 2)  # B = B1 · (y − cy)
    C1 = (sa / rx) ** 2 + (ca / ry) ** 2        # C = C1 · (y − cy)² − 1
    ext = math.hypot(rx * sa, ry * ca)          # полувысота описанного прямоугольника повёрнутого эллипса
    y0, rows, y = _ys(cy - ext, cy + ext)
    d = y - cy
    q = (B1 * d) ** 2 - A * (C1 * d * d - 1)
    ok = q > 0
    w = np.sqrt(np.where(ok, q, 0.0)) / A
    c = cx - B1 * d / A
    o = ok.astype(np.float64)
    return _sweep(y0, rows, np.stack([c - w, c + w], 1), np.stack([o, -o], 1))


def ring(cx, cy, r, width):
    """Контур окружности, центрированный на радиусе r (canvas stroke)."""
    ro = r + width / 2
    ri = max(0.0, r - width / 2)
    y0, rows, y = _ys(cy - ro, cy + ro)
    d = y - cy
    qo = ro * ro - d * d
    qi = ri * ri - d * d
    ok_o = qo > 0
    ok_i = (qi > 0) & (ri > 0)
    wo = np.sqrt(np.where(ok_o, qo, 0.0))
    wi = np.sqrt(np.where(ok_i, qi, 0.0))
    a = ok_o.astype(np.float64)
    b = ok_i.astype(np.float64)
    return _sweep(y0, rows, np.stack([cx - wo, cx - wi, cx + wi, cx + wo], 1), np.stack([a, -b, b, -a], 1))


def rect(x0, y0, x1, y1):
    """Оси-параллельный прямоугольник [x0, x1] × [y0, y1] — точно (сепарабельно)."""
    ix0, ix1 = math.floor(x0), math.ceil(x1)
    iy0, iy1 = math.floor(y0), math.ceil(y1)
    if ix1 <= ix0 or iy1 <= iy0:
        return None
    j = np.arange(ix0, ix1)
    i = np.arange(iy0, iy1)
    covx = np.clip(x1 - j, 0, 1) - np.clip(x0 - j, 0, 1)
    covy = np.clip(y1 - i, 0, 1) - np.clip(y0 - i, 0, 1)
    return iy0, ix0, (covy[:, None] * covx[None, :]).astype(np.float32)


def _clip_half(lo, hi, ok, px, py, tx, ty, y):
    """Интервалы [lo, hi] (маска ok) на подстроках y обрезать полуплоскостью (p − p0)·t ≥ 0."""
    if abs(tx) > 1e-12:
        cut = px - (y - py) * ty / tx
        if tx > 0:
            lo = np.where(ok, np.maximum(lo, cut), lo)
        else:
            hi = np.where(ok, np.minimum(hi, cut), hi)
    else:
        ok = ok & ((y - py) * ty >= 0)
    return lo, hi, ok & (lo < hi)


def _cap_disc(px, py, half, tx, ty, y):
    """Половина круга (px, py, half) со стороны полуплоскости (p − p0)·t ≥ 0 → [lo, hi], ok."""
    q = half * half - (y - py) ** 2
    ok = q > 0
    w = np.sqrt(np.where(ok, q, 0.0))
    return _clip_half(px - w, px + w, ok, px, py, tx, ty, y)


def capsule(x1, y1, x2, y2, half, caps=True):
    """Отрезок толщиной 2·half: круглые концы (lineCap='round') или плоские ('butt')."""
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy)
    if L < 1e-9:
        return disc(x1, y1, half) if caps else None
    nx, ny = dy / L * half, -dx / L * half
    q = ((x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny))
    pad = half if caps else 0
    y0, rows, y = _ys(min(p[1] for p in q) - pad, max(p[1] for p in q) + pad)
    lo = np.full(y.shape, BIG)
    hi = np.full(y.shape, -BIG)
    for k in range(4):  # тело — выпуклый четырёхугольник: на подстроке [min пересечений, max]
        (ax, ay), (bx, by) = q[k], q[(k + 1) % 4]
        if ay == by:
            continue
        m = (y >= min(ay, by)) & (y < max(ay, by))
        x = ax + (y - ay) * (bx - ax) / (by - ay)
        lo = np.where(m, np.minimum(lo, x), lo)
        hi = np.where(m, np.maximum(hi, x), hi)
    ok = lo < hi
    cs, ss = [lo, hi], [ok.astype(np.float64), -ok.astype(np.float64)]
    if caps:  # концы — половины кругов по ту сторону плоских торцов тела
        for px, py, tx, ty in ((x1, y1, -dx, -dy), (x2, y2, dx, dy)):
            l, h, o = _cap_disc(px, py, half, tx, ty, y)
            cs += [l, h]
            ss += [o.astype(np.float64), -o.astype(np.float64)]
    return _sweep(y0, rows, np.stack(cs, 1), np.stack(ss, 1))


def arc(cx, cy, r, half, a0, a1, caps=True):
    """Дуга радиуса r толщиной 2·half от a0 до a1 (a1 − a0 < π); caps — круглые концы: bool или (в начале, в конце).
    Кольцевой сектор в клине + внешние половины концевых кругов — части не пересекаются."""
    if a1 <= a0:
        return None
    c0, c1 = (caps, caps) if isinstance(caps, bool) else caps
    ro = r + half
    ri = max(0.0, r - half)
    # строки — только по фактическому размаху дуги: концы внешней дуги и её верх/низ, если внутри
    def inside(a):
        return (a - a0) % (2 * math.pi) <= a1 - a0

    ys = [cy + ro * math.sin(a0), cy + ro * math.sin(a1)]
    if inside(-math.pi / 2):
        ys.append(cy - ro)
    if inside(math.pi / 2):
        ys.append(cy + ro)
    y0, rows, y = _ys(min(ys) - half, max(ys) + half)
    d = y - cy
    qo = ro * ro - d * d
    qi = ri * ri - d * d
    ok_o = qo > 0
    ok_i = (qi > 0) & (ri > 0)
    wo = np.sqrt(np.where(ok_o, qo, 0.0))
    wi = np.sqrt(np.where(ok_i, qi, 0.0))
    wl = np.full(y.shape, -BIG)
    wh = np.full(y.shape, BIG)
    wok = np.ones(y.shape, bool)
    # клин между лучами: угол ≥ a0 — полуплоскость (p − c)·(−sin a0, cos a0) ≥ 0; угол ≤ a1 — наоборот
    for a, tx, ty in ((a0, -math.sin(a0), math.cos(a0)), (a1, math.sin(a1), -math.cos(a1))):
        wl, wh, wok = _clip_half(wl, wh, wok, cx, cy, tx, ty, y)
    oL, oR = np.maximum(cx - wo, wl), np.minimum(cx + wo, wh)
    iL, iR = np.maximum(cx - wi, wl), np.minimum(cx + wi, wh)
    ok_o = ok_o & wok & (oL < oR)
    ok_i = ok_i & wok & (iL < iR)
    cs = [oL, iL, iR, oR]
    ss = [ok_o.astype(np.float64), -ok_i.astype(np.float64), ok_i.astype(np.float64), -ok_o.astype(np.float64)]
    if caps:  # концевые круги, внешняя половина каждого (внутренняя уже покрыта сектором)
        for a, tx, ty, on in ((a0, math.sin(a0), -math.cos(a0), c0), (a1, -math.sin(a1), math.cos(a1), c1)):
            if not on:
                continue
            l, h, o = _cap_disc(cx + r * math.cos(a), cy + r * math.sin(a), half, tx, ty, y)
            cs += [l, h]
            ss += [o.astype(np.float64), -o.astype(np.float64)]
    return _sweep(y0, rows, np.stack(cs, 1), np.stack(ss, 1))
