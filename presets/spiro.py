# Спирограф: порция src/presets/spiro.js.
import math
from engine.stage import Sim
from engine.canvas import Board
from engine.color import palette, PALETTE_OPTIONS
from presets.common import js_round

TAU = math.pi * 2

def spiro_create(p, api):
    cx, cy, rng = api.cx, api.cy, api.rng
    S = p['size']
    size = math.ceil(S * 2 + 60)
    ox = cx - size / 2; oy = cy - size / 2
    board = Board(size, size, api.ss)  # в разрешении сцены: сглаживание линий получается при уменьшении кадра, как AA canvas
    Rg = S; rg = (S * p['teeth']) / max(p['teeth'] + 1, p['ring']); d = rg * p['pen']

    def gcd(a, b):
        return gcd(b, a % b) if b else a

    g0 = gcd(js_round(p['teeth']), js_round(p['ring']))
    loops = js_round(p['teeth']) / g0  # число оборотов до замыкания
    fr_raw = [2 + rng.int(0, 2), 3 + rng.int(0, 2), 2 + rng.int(0, 2), 3 + rng.int(0, 2)]
    fr = [f * (1 + (rng() - 0.5) * p['detune'] * 2) for f in fr_raw]
    ph = [0, rng() * TAU, rng() * TAU, rng() * TAU]
    rose_k = js_round(p['teeth']) / js_round(p['ring'] / 10 or 1)
    t_end = loops * TAU if p['mode'] == 'spiro' else (TAU * max(1, js_round(p['ring'] / 10)) if p['mode'] == 'rose' else 160)
    u = 0; prev = None; done = False

    def at(s):
        if p['mode'] == 'spiro':
            k = (Rg - rg) / rg
            return (cx + (Rg - rg) * math.cos(s) + d * math.cos(k * s),
                    cy + (Rg - rg) * math.sin(s) - d * math.sin(k * s))
        if p['mode'] == 'rose':
            r = S * 0.95 * math.cos(rose_k * s) * (0.6 + 0.4 * p['pen'])
            return (cx + r * math.cos(s), cy + r * math.sin(s))
        e = math.exp(-p['damp'] * s); A = S * 0.48
        return (cx + A * e * (math.sin(fr[0] * s + ph[0]) + math.sin(fr[1] * s + ph[1])),
                cy + A * e * (math.sin(fr[2] * s + ph[2]) + math.sin(fr[3] * s + ph[3])))

    sim = Sim()

    def step(h):
        nonlocal u, prev, done
        if done:
            u += h
            return
        rate = (1.2 if p['mode'] == 'harmono' else 1.6) * p['speed']
        steps = 6
        for i in range(steps):
            u += (h * rate) / steps
            pt = at(u)
            if prev:
                board.line(prev[0] - ox, prev[1] - oy, pt[0] - ox, pt[1] - oy,
                           palette(p['palette'], (u / t_end) * p['cycles']), p['width'])
            prev = pt
        if u >= t_end:
            done = True
            sim.finished = True
            api.sound('note', {'i': 12})

    def render(g):
        g.paste(board, ox, oy)
        if not prev:
            return
        if p['gears'] and p['mode'] == 'spiro' and not done:
            k = (Rg - rg) / rg
            mx = cx + (Rg - rg) * math.cos(u); my = cy + (Rg - rg) * math.sin(u)
            g.circle(cx, cy, Rg, stroke='rgba(255,255,255,0.18)', width=3)
            g.circle(mx, my, rg, stroke='rgba(255,255,255,0.35)', width=3)
            g.line(mx, my, mx + d * math.cos(k * u), my - d * math.sin(k * u),
                   'rgba(255,255,255,0.35)', 3)
        c = palette(p['palette'], (u / t_end) * p['cycles'])
        g.circle(prev[0], prev[1], 10, fill=c)
        g.circle(prev[0], prev[1], 4, fill='#fff')

    def stats():
        return [['Нарисовано', f'{min(100, js_round((u / t_end) * 100))}%']]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim

SPIRO = {
    'id': 'spiro', 'cat': 'art', 'isNew': True,
    'title': 'Спирограф',
    'desc': 'Гипнотические узоры спирографа и гармонографа рисуются светящимся пером прямо на глазах.',
    'params': [
        {'key': 'mode', 'label': 'Режим', 'type': 'select', 'def': 'spiro',
         'options': [['spiro', 'Спирограф (шестерёнки)'], ['harmono', 'Гармонограф (маятники)'], ['rose', 'Роза']]},
        {'key': 'teeth', 'label': 'Зубцов малой шестерни', 'type': 'range', 'min': 5, 'max': 95, 'step': 1, 'def': 37, 'rand': [11, 80]},
        {'key': 'ring', 'label': 'Зубцов большой шестерни', 'type': 'range', 'min': 40, 'max': 150, 'step': 1, 'def': 96, 'rand': [60, 144]},
        {'key': 'pen', 'label': 'Положение пера', 'type': 'range', 'min': 0.1, 'max': 1.4, 'step': 0.01, 'def': 0.82, 'rand': [0.4, 1.2]},
        {'key': 'size', 'label': 'Размер', 'type': 'range', 'min': 200, 'max': 500, 'step': 1, 'def': 440},
        {'key': 'speed', 'label': 'Скорость рисования', 'type': 'range', 'min': 0.2, 'max': 8, 'step': 0.1, 'def': 2, 'unit': '×', 'rand': [1, 4]},
        {'key': 'damp', 'label': 'Затухание (гармонограф)', 'type': 'range', 'min': 0, 'max': 0.1, 'step': 0.001, 'def': 0.012},
        {'key': 'detune', 'label': 'Расстройка частот', 'type': 'range', 'min': 0, 'max': 0.05, 'step': 0.001, 'def': 0.012, 'rand': [0.002, 0.03]},
        {'key': 'width', 'label': 'Толщина линии', 'type': 'range', 'min': 0.5, 'max': 8, 'step': 0.5, 'def': 2.5, 'rand': [1.5, 4]},
        {'key': 'palette', 'label': 'Палитра', 'type': 'select', 'def': 'neon', 'options': PALETTE_OPTIONS},
        {'key': 'cycles', 'label': 'Перелив цвета', 'type': 'range', 'min': 0.2, 'max': 10, 'step': 0.1, 'def': 2.5},
        {'key': 'gears', 'label': 'Показывать шестерни', 'type': 'toggle', 'def': True},
    ],
    'create': spiro_create,
}
