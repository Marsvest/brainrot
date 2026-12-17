# Неоновый калейдоскоп: порция src/presets/neonDraw.js.
import math
import numpy as np
from engine.stage import Sim
from engine.canvas import Board
from engine.physics import TAU, contain_in_circle, set_speed
from engine.color import hsl_to_hex


def neon_create(p, api):
    cx, cy, rng = api.cx, api.cy, api.rng
    R = p['R']; size = math.ceil(R * 2 + 20); ox = cx - size / 2; oy = cy - size / 2
    board = Board(size, size, 1)  # в браузере offscreen-доска всегда 1×
    balls = []
    for i in range(p['balls']):
        a = rng() * TAU; d = rng() * R * 0.5
        v = rng() * TAU
        balls.append({'x': cx + math.cos(a) * d, 'y': cy + math.sin(a) * d,
                      'vx': math.cos(v) * p['speed'], 'vy': math.sin(v) * p['speed'], 'r': 6,
                      'px': 0.0, 'py': 0.0, 'hue': p['hue'] + i * (360 / p['balls']) * 0.35})
    for b in balls:
        b['px'] = b['x']; b['py'] = b['y']
    t = 0; bounces = 0; fade_acc = 0
    S = round(p['sym'])

    def stroke(x1, y1, x2, y2, color):
        def rx(x, y, a):
            c = math.cos(a); s = math.sin(a)
            return (size / 2 + (x - cx) * c - (y - cy) * s, size / 2 + (x - cx) * s + (y - cy) * c)
        for k in range(S):
            a = (k * TAU) / S
            A = rx(x1, y1, a); B = rx(x2, y2, a)
            board.line(A[0], A[1], B[0], B[1], color, p['width'])
            if p['mirror'] and S > 1:
                A2 = rx(x1, 2 * cy - y1, a); B2 = rx(x2, 2 * cy - y2, a)
                board.line(A2[0], A2[1], B2[0], B2[1], color, p['width'])
    sim = Sim()

    def step(h):
        nonlocal t, bounces, fade_acc
        t += h
        fade_acc += h
        if p['fade'] > 0 and fade_acc > 0.1:
            # source-over чёрным с альфой: буфер доски тускнеет
            k = 1 - min(1, p['fade'] * fade_acc * 0.5)
            board.buf[:] = (board.buf * k).astype(np.uint8)
            fade_acc = 0
        for b in balls:
            b['vy'] += p['gravity'] * h
            b['x'] += b['vx'] * h; b['y'] += b['vy'] * h
            if contain_in_circle(b, cx, cy, R, 1) > 30:
                bounces += 1
                api.sound('note', {'i': bounces, 'v': 0.4})
                set_speed(b, p['speed'])
            dist = math.hypot(b['x'] - b['px'], b['y'] - b['py'])
            if dist > 2:
                stroke(b['px'], b['py'], b['x'], b['y'], hsl_to_hex((b['hue'] + t * p['hueSpeed']) % 360, 95, 58))
                b['px'] = b['x']; b['py'] = b['y']
        sim.finished = t > p['duration']

    def render(g):
        g.paste(board, ox, oy)
        g.circle(cx, cy, R + 6, stroke='rgba(255,255,255,0.18)', width=3)
        if p['showBalls']:
            for b in balls:
                g.circle(b['x'], b['y'], 7, fill='#fff')

    def stats():
        return [['Отскоков', bounces], ['Время', str(int(t)) + ' с']]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


NEON = {
    'id': 'neon',
    'cat': 'art',
    'isNew': True,
    'title': 'Неоновый калейдоскоп',
    'desc': 'Шарики отскакивают от стенок и рисуют неоновые линии, отражённые как в калейдоскопе — получается мандала.',
    'params': [
        {'key': 'balls', 'label': 'Шариков-кисточек', 'type': 'range', 'min': 1, 'max': 8, 'step': 1, 'def': 3, 'rand': [1, 5]},
        {'key': 'sym', 'label': 'Симметрия', 'type': 'range', 'min': 1, 'max': 12, 'step': 1, 'def': 6, 'unit': '×', 'rand': [3, 10]},
        {'key': 'mirror', 'label': 'Зеркальные отражения', 'type': 'toggle', 'def': True},
        {'key': 'R', 'label': 'Радиус', 'type': 'range', 'min': 200, 'max': 520, 'step': 1, 'def': 450},
        {'key': 'speed', 'label': 'Скорость', 'type': 'range', 'min': 100, 'max': 1500, 'step': 10, 'def': 520, 'rand': [300, 900]},
        {'key': 'gravity', 'label': 'Гравитация', 'type': 'range', 'min': 0, 'max': 2000, 'step': 10, 'def': 0, 'rand': [0, 900]},
        {'key': 'width', 'label': 'Толщина линий', 'type': 'range', 'min': 1, 'max': 14, 'step': 0.5, 'def': 3, 'rand': [1.5, 6]},
        {'key': 'hue', 'label': 'Оттенок', 'type': 'range', 'min': 0, 'max': 360, 'step': 1, 'def': 280, 'unit': '°'},
        {'key': 'hueSpeed', 'label': 'Перелив цвета', 'type': 'range', 'min': 0, 'max': 120, 'step': 1, 'def': 30, 'unit': '°/с', 'rand': [10, 80]},
        {'key': 'fade', 'label': 'Затухание рисунка', 'type': 'range', 'min': 0, 'max': 1, 'step': 0.01, 'def': 0.08},
        {'key': 'duration', 'label': 'Длительность', 'type': 'range', 'min': 10, 'max': 120, 'step': 1, 'def': 45, 'unit': 'с', 'rand': [30, 60]},
        {'key': 'showBalls', 'label': 'Показывать шарики', 'type': 'toggle', 'def': True},
    ],
    'create': neon_create,
}
