# Разбивалка: порция src/presets/smasher.js.
import math
from types import SimpleNamespace
from PIL import Image, ImageDraw
from engine.stage import Sim
from engine.canvas import G
from engine.physics import TAU, contain_in_circle, clamp_speed
from engine.color import palette, PALETTE_OPTIONS, hex_to_rgb
from presets.common import js_round


def smash_create(p, api):
    cx, cy, rng, fx = api.cx, api.cy, api.rng, api.fx
    R = p['R']; dot = p['dot']; sp = dot * 2 + 1.2
    # доска со статичными шариками рисуется один раз в отдельный canvas, потом только «стираем».
    # BS = 4: точки и стирание рисуются с запасом по разрешению — края и зазоры между точками сглаживаются
    # при уменьшении, как антиалиасинг canvas (в 1× у PIL края жёсткие, «съеденная» дорожка получается гребёнкой)
    size = math.ceil(R * 2 + 8); ox = cx - size / 2; oy = cy - size / 2
    BS = 4
    im = Image.new('RGBA', (size * BS, size * BS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    xs = []; ys = []; cols = []
    row_h = (sp * math.sqrt(3)) / 2
    spiral_k = 0.9 + rng() * 0.6
    row = -1
    y = -R
    while y <= R:
        row += 1
        x = -R + (sp / 2 if row % 2 else 0)
        while x <= R:
            dd = math.hypot(x, y)
            if dd <= R - dot - 2:
                ang = math.atan2(y, x) / TAU + 0.5
                style = p['style']
                if style == 'stripes':
                    tt = int((y + R) / p['band']) * 0.137
                elif style == 'rings':
                    tt = int(dd / p['band']) * 0.11
                elif style == 'radial':
                    tt = ang * 3
                elif style == 'checker':
                    tt = ((int((x + R) / p['band']) + int((y + R) / p['band'])) % 2) * 0.5 + int(dd / p['band']) * 0.05
                elif style == 'noise':
                    tt = rng()
                else:
                    tt = ang + (dd / (p['band'] * 4)) * spiral_k
                xs.append(cx + x); ys.append(cy + y); cols.append(hex_to_rgb(palette(p['palette'], tt)))
            x += sp
        y += row_h
    N = len(xs)
    alive = [1] * N
    for i in range(N):
        bx, by = (xs[i] - ox) * BS, (ys[i] - oy) * BS
        d.ellipse([bx - dot * BS, by - dot * BS, bx + dot * BS, by + dot * BS], fill=(*cols[i], 255))
    # сетка для быстрого поиска
    cs = sp * 2; gw = math.ceil(size / cs) + 2
    grid = [[] for _ in range(gw * gw)]
    for i in range(N):
        grid[int((ys[i] - oy) / cs) * gw + int((xs[i] - ox) / cs)].append(i)
    board = SimpleNamespace(im=im, ss=BS, w=size, h=size)
    wreckers = []
    for k in range(p['wreckers']):
        a = rng() * TAU
        wreckers.append({'x': cx + math.cos(a) * R * 0.2 * k, 'y': cy - R * 0.6 + k * 30,
                         'vx': math.cos(a) * p['speed'], 'vy': math.sin(a) * p['speed'] * 0.4,
                         'r': p['wreckR'], 'trail': []})
    t = 0; killed = 0; done_t = -1; pop_acc = 0

    def smash(w):
        nonlocal killed, pop_acc
        rr = w['r'] + dot
        gx0 = int((w['x'] - rr - ox) / cs); gx1 = int((w['x'] + rr - ox) / cs)
        gy0 = int((w['y'] - rr - oy) / cs); gy1 = int((w['y'] + rr - oy) / cs)
        hits = 0
        m = None; dm = None; mbx = mby = 0
        for gy in range(gy0, gy1 + 1):
            for gx in range(gx0, gx1 + 1):
                if gx < 0 or gy < 0 or gx >= gw or gy >= gw:
                    continue
                for i in grid[gy * gw + gx]:
                    if not alive[i]:
                        continue
                    dx = xs[i] - w['x']; dy = ys[i] - w['y']
                    if dx * dx + dy * dy > rr * rr:
                        continue
                    alive[i] = 0; killed += 1; hits += 1
                    # destination-out: точка стирается с доски одной маской за вызов
                    if m is None:
                        msz = (int(rr * 2) + 4) * BS
                        m = Image.new('L', (msz, msz), 0); dm = ImageDraw.Draw(m)
                        mbx = (int(w['x'] - rr - ox) - 2) * BS; mby = (int(w['y'] - rr - oy) - 2) * BS
                    lx = (xs[i] - ox) * BS - mbx; ly = (ys[i] - oy) * BS - mby
                    # радиус стирания dot+0.6, а не dot+1: PIL растеризует эллипс с запасом ~0.5 px и задевает
                    # соседние живые точки (до них dot+1.2), в canvas геометрия точная — края дорожки чистые
                    e = (dot + 0.6) * BS
                    dm.ellipse([lx - e, ly - e, lx + e, ly + e], fill=255)
                    dd = math.hypot(dx, dy) or 1; s = rng.range(150, 520)
                    fx.add(xs[i], ys[i], (dx / dd) * s + w['vx'] * 0.35, (dy / dd) * s + w['vy'] * 0.35, {
                        'life': rng.range(0.5, 1.2), 'size': dot * 1.1, 'color': cols[i], 'g': 1200, 'drag': 1.2, 'kind': 2,
                    })
        if hits:
            im.paste((0, 0, 0, 0), (mbx, mby), m)
            pop_acc += hits
            api.shake(min(3, hits * 0.15))
            if p['grow']:
                w['r'] = min(p['wreckR'] * 2.2, w['r'] + hits * 0.012)
            a = (rng() - 0.5) * 0.06 * min(4, hits)
            c = math.cos(a); s = math.sin(a)
            w['vx'], w['vy'] = w['vx'] * c - w['vy'] * s, w['vx'] * s + w['vy'] * c
    sim = Sim()

    def step(h):
        nonlocal t, done_t, pop_acc
        t += h
        for w in wreckers:
            sub = max(1, math.ceil((math.hypot(w['vx'], w['vy']) * h) / dot))
            hh = h / sub
            for s in range(sub):
                w['vy'] += p['gravity'] * hh
                w['x'] += w['vx'] * hh; w['y'] += w['vy'] * hh
                imp = contain_in_circle(w, cx, cy, R + 4, 1)
                if imp > 50:
                    api.sound('thud', {'v': min(1, imp / 1500)}); api.shake(3)
                smash(w)
            clamp_speed(w, p['speed'] * 0.6, p['speed'] * 1.8)
            w['trail'].extend([w['x'], w['y']])
            if len(w['trail']) > 40:
                del w['trail'][:2]
        for a in range(len(wreckers)):
            for b in range(a + 1, len(wreckers)):
                A = wreckers[a]; B = wreckers[b]
                dx = B['x'] - A['x']; dy = B['y'] - A['y']; dd = math.hypot(dx, dy); RR = A['r'] + B['r']
                if dd < RR and dd > 0:
                    nx = dx / dd; ny = dy / dd; ov = (RR - dd) / 2
                    A['x'] -= nx * ov; A['y'] -= ny * ov; B['x'] += nx * ov; B['y'] += ny * ov
                    vn = (B['vx'] - A['vx']) * nx + (B['vy'] - A['vy']) * ny
                    if vn < 0:
                        A['vx'] += vn * nx; A['vy'] += vn * ny; B['vx'] -= vn * nx; B['vy'] -= vn * ny
        if pop_acc > 0:
            api.sound('pop', {'v': min(1, 0.4 + pop_acc * 0.1)})
            pop_acc = 0
        if done_t < 0 and (killed >= N * 0.995 or t > 120):
            done_t = t
        sim.finished = done_t >= 0 and t - done_t > 1.5

    def render(g):
        g.paste(board, ox, oy)
        g.circle(cx, cy, R + 6, stroke=p['rimColor'], width=5)
        for w in wreckers:
            tr = w['trail']
            n = len(tr)
            g.lighter(True)  # шлейф сложением, как в canvas
            for k in range(2, n, 2):
                g.set_alpha((k / n) * 0.25)
                g.line(tr[k - 2], tr[k - 1], tr[k], tr[k + 1], '#ffffff', w['r'] * 1.6 * (k / n), cap='round')
            g.lighter(False)
            g.set_alpha(1)
            g.circle(w['x'], w['y'], w['r'], fill='#0b0b0f', stroke='#fff', width=max(3, w['r'] * 0.12))
            if p['face']:
                s = math.hypot(w['vx'], w['vy']) or 1
                lx = (w['vx'] / s) * w['r'] * 0.25; ly = (w['vy'] / s) * w['r'] * 0.25
                for sx in (-1, 1):
                    g.circle(w['x'] + sx * w['r'] * 0.33 + lx, w['y'] - w['r'] * 0.15 + ly, w['r'] * 0.2, fill='#fff')
                for sx in (-1, 1):
                    g.circle(w['x'] + sx * w['r'] * 0.33 + lx * 1.4, w['y'] - w['r'] * 0.15 + ly * 1.4,
                             w['r'] * 0.09, fill='#0b0b0f')

    def stats():
        return [['Осталось', str(max(0, js_round((1 - killed / N) * 100))) + '%'], ['Сбито', killed]]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


SMASH = {
    'id': 'smash',
    'title': 'Разбивалка',
    'desc': 'Тяжёлый шар-разрушитель прорубает плотную мозаику из тысяч цветных шариков.',
    'params': [
        {'key': 'R', 'label': 'Радиус арены', 'type': 'range', 'min': 250, 'max': 520, 'step': 1, 'def': 430, 'rand': [360, 490]},
        {'key': 'dot', 'label': 'Размер шариков', 'type': 'range', 'min': 3, 'max': 16, 'step': 0.5, 'def': 7, 'rand': [5, 10]},
        {'key': 'style', 'label': 'Стиль', 'type': 'select', 'def': 'spiral',
         'options': [['spiral', 'Спираль'], ['stripes', 'Полосы'], ['rings', 'Кольца'], ['radial', 'Лучи'], ['checker', 'Шахматы'], ['noise', 'Конфетти']]},
        {'key': 'palette', 'label': 'Цветовой стиль', 'type': 'select', 'def': 'rainbow', 'options': PALETTE_OPTIONS},
        {'key': 'band', 'label': 'Ширина полосы', 'type': 'range', 'min': 10, 'max': 220, 'step': 1, 'def': 70, 'rand': [30, 140]},
        {'key': 'wreckR', 'label': 'Размер разбивалки', 'type': 'range', 'min': 12, 'max': 90, 'step': 1, 'def': 34, 'rand': [22, 55]},
        {'key': 'speed', 'label': 'Скорость разбивалки', 'type': 'range', 'min': 200, 'max': 2200, 'step': 10, 'def': 900, 'rand': [600, 1400]},
        {'key': 'gravity', 'label': 'Гравитация', 'type': 'range', 'min': 0, 'max': 2500, 'step': 10, 'def': 900, 'rand': [0, 1500]},
        {'key': 'wreckers', 'label': 'Разбивалок', 'type': 'range', 'min': 1, 'max': 5, 'step': 1, 'def': 1, 'rand': [1, 2]},
        {'key': 'grow', 'label': 'Растёт от ударов', 'type': 'toggle', 'def': False},
        {'key': 'face', 'label': 'Мордочка', 'type': 'toggle', 'def': True},
        {'key': 'rimColor', 'label': 'Цвет обода', 'type': 'color', 'def': '#e6f0b8'},
    ],
    'create': smash_create,
}
