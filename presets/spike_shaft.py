# Шахта с шипами: порция src/presets/spikeShaft.js.
import math
from engine.stage import Sim
from engine.physics import TAU, collide_segment, collide_all, clamp_speed
from engine.color import hsl_to_hex
from presets.common import js_round

SHAPES = ['triangle', 'square', 'circle', 'star']


def shape_pts(shape, r):
    """Вершины фигуры вокруг (0,0) — порция drawShape() (круг рисуется напрямую)."""
    if shape == 'square':
        k = r * 0.75
        return [(-k, -k), (k, -k), (k, k), (-k, k)]
    n = 10 if shape == 'star' else 3
    pts = []
    for i in range(n):
        rr = (r * 0.45 if i % 2 else r * 1.05) if shape == 'star' else r
        a = (i / n) * TAU - math.pi / 2
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    return pts


def shaft_create(p, api):
    cx, cy, rng, fx = api.cx, api.cy, api.rng, api.fx
    w = p['width']; xl = cx - w / 2; xr = cx + w / 2
    top = cy - p['height'] / 2; bottom = cy + p['height'] / 2
    spike_bottom = bottom - min(260, p['height'] * 0.25)
    length = min(p['len'], w * 0.32)
    exit_w = min(p['exitW'], w * 0.6)
    n = js_round(p['spikes']); step = (spike_bottom - top) / n
    left = [(xl, top)]
    for i in range(n):
        left.append((xl + length, top + step * (i + 0.5)))
        left.append((xl, top + step * (i + 1)))
    left.append((cx - exit_w / 2, bottom))
    right = [(2 * cx - x, y) for x, y in left]
    segs = []
    for poly in (left, right):
        for i in range(len(poly) - 1):
            segs.append([*poly[i], *poly[i + 1]])
    segs.append([xl, top, xr, top])
    items = []
    t = 0; exits = 0; exit_flash = 0; hue = rng() * 360

    def spawn():
        nonlocal hue
        a = rng.range(0.2, math.pi - 0.2)
        x = rng.range(xl + length + p['size'] * 1.5, xr - length - p['size'] * 1.5)
        y = top + p['size'] + 8 + rng() * 30
        rot = rng() * TAU; vr = rng.range(-4, 4)
        hue = (hue + 23) % 360
        shape = rng.pick(SHAPES) if p['shape'] == 'mix' else p['shape']
        items.append({'x': x, 'y': y, 'vx': math.cos(a) * p['speed'], 'vy': math.sin(a) * p['speed'] * 0.5,
                      'r': p['size'], 'rot': rot, 'vr': vr, 'hue': hue, 'shape': shape, 'hit': 0})

    for i in range(p['start']):
        spawn()
    sim = Sim()  # finished всегда False: шахта бесконечна

    def step(h):
        nonlocal t, exits, exit_flash
        t += h
        exit_flash = max(0, exit_flash - h * 3)
        max_v = 0
        for b in items:
            max_v = max(max_v, abs(b['vx']) + abs(b['vy']))
        sub = min(8, max(2, math.ceil((max_v * h) / (p['size'] * 0.7)))); hh = h / sub
        for s in range(sub):
            for b in items:
                b['vy'] += p['fall'] * hh
                b['x'] += b['vx'] * hh; b['y'] += b['vy'] * hh
                b['rot'] += b['vr'] * hh
                b['hit'] = max(0, b['hit'] - hh * 4)
                for sg in segs:
                    imp = collide_segment(b, sg[0], sg[1], sg[2], sg[3], 3, 1)
                    if imp > 80:
                        b['hit'] = 1; b['vr'] = rng.range(-8, 8)
                        if len(items) < 60:
                            api.sound('tick', {'i': int(b['hue'] / 40), 'v': 0.5})
                        if len(items) < 120:
                            fx.burst(rng, b['x'], b['y'], 3, {'speed': 150, 'life': 0.3, 'size': 4, 'color': p['wallColor']})
                clamp_speed(b, p['speed'] * 0.7, p['speed'] * 2.2 + p['fall'])
            collide_all(items, p['size'], 0.95)
        for i in range(len(items) - 1, -1, -1):
            b = items[i]
            if b['y'] > bottom + b['r'] * 2 or b['y'] < top - 400 or b['x'] < xl - 200 or b['x'] > xr + 200:
                items.pop(i)
                exits += 1; exit_flash = 1
                api.sound('exit')
                fx.burst(rng, b['x'], bottom + 10, 14, {'speed': 260, 'life': 0.6, 'size': 5,
                                                        'color': p['exitColor'], 'g': 600})
                k = 2 if len(items) + 2 <= p['limit'] else (1 if len(items) + 1 <= p['limit'] else 0)
                for j in range(max(1, k)):
                    spawn()
        if not items:
            spawn()

    def render(g):
        # lineJoin/lineCap='round' в JS → сегменты контура с круглыми концами
        for poly in (left, right):
            g.polyline(poly, p['wallColor'], 6, cap='round')
        g.line(xl, top, xr, top, p['wallColor'], 6, cap='round')
        g.line(cx - exit_w / 2 + 8, bottom + 14, cx + exit_w / 2 - 8, bottom + 14, p['exitColor'],
               12 + exit_flash * 10, cap='round')
        for b in items:
            c = hsl_to_hex(b['hue'], 95, 62) if p['rainbow'] else p['shapeColor']
            sc = '#fff' if b['hit'] > 0 else c
            if b['shape'] == 'circle':
                g.set_alpha(0.25); g.circle(b['x'], b['y'], b['r'] * 0.9, fill=c); g.set_alpha(1)
                g.circle(b['x'], b['y'], b['r'] * 0.9, stroke=sc, width=4)
            else:
                cs, sn = math.cos(b['rot']), math.sin(b['rot'])
                pts = [(b['x'] + x * cs - y * sn, b['y'] + x * sn + y * cs) for x, y in shape_pts(b['shape'], b['r'])]
                g.set_alpha(0.25); g.polygon(pts, fill=c); g.set_alpha(1)
                g.polyline(pts + pts[:1], sc, 4, cap='round')

    def stats():
        return [['Фигур', len(items)], ['Вылетов', exits]]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


SHAFT = {
    'id': 'shaft',
    'title': 'Шахта с шипами',
    'desc': 'Фигуры плавают между шипами, вылет через выход — две новые сверху.',
    'params': [
        {'key': 'spikes', 'label': 'Количество шипов', 'type': 'range', 'min': 3, 'max': 16, 'step': 1, 'def': 8, 'rand': [5, 12]},
        {'key': 'width', 'label': 'Ширина', 'type': 'range', 'min': 360, 'max': 1000, 'step': 1, 'def': 600, 'rand': [480, 800]},
        {'key': 'len', 'label': 'Длина шипов', 'type': 'range', 'min': 20, 'max': 200, 'step': 1, 'def': 80, 'rand': [40, 130]},
        {'key': 'shape', 'label': 'Форма', 'type': 'select', 'def': 'triangle',
         'options': [['triangle', 'Треугольник'], ['square', 'Квадрат'], ['circle', 'Круг'], ['star', 'Звезда'], ['mix', 'Микс']]},
        {'key': 'start', 'label': 'Фигур в начале', 'type': 'range', 'min': 1, 'max': 20, 'step': 1, 'def': 3, 'rand': [1, 6]},
        {'key': 'size', 'label': 'Размер фигур', 'type': 'range', 'min': 8, 'max': 50, 'step': 1, 'def': 18, 'rand': [12, 28]},
        {'key': 'speed', 'label': 'Скорость фигур', 'type': 'range', 'min': 100, 'max': 1500, 'step': 10, 'def': 420, 'rand': [250, 800]},
        {'key': 'fall', 'label': 'Скорость падения', 'type': 'range', 'min': 0, 'max': 1500, 'step': 10, 'def': 260, 'rand': [100, 600]},
        {'key': 'exitW', 'label': 'Ширина выхода', 'type': 'range', 'min': 40, 'max': 300, 'step': 1, 'def': 110, 'rand': [70, 170]},
        {'key': 'limit', 'label': 'Лимит фигур', 'type': 'range', 'min': 10, 'max': 400, 'step': 1, 'def': 160, 'rand': [80, 250]},
        {'key': 'height', 'label': 'Высота шахты', 'type': 'range', 'min': 600, 'max': 1300, 'step': 10, 'def': 1060},
        {'key': 'rainbow', 'label': 'Разноцветные фигуры', 'type': 'toggle', 'def': True},
        {'key': 'wallColor', 'label': 'Цвет стен', 'type': 'color', 'def': '#e9f5b0'},
        {'key': 'shapeColor', 'label': 'Цвет фигур', 'type': 'color', 'def': '#ffffff'},
        {'key': 'exitColor', 'label': 'Цвет выхода', 'type': 'color', 'def': '#22e06b'},
    ],
    'create': shaft_create,
}
