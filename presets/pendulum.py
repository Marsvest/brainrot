# Волна маятников: порция src/presets/pendulum.js.
import math
from engine.stage import Sim
from engine.physics import TAU, DEG
from engine.color import palette, PALETTE_OPTIONS
from presets.common import js_round


def pendulum_create(p, api):
    cx, cy = api.cx, api.cy
    N = round(p['n']); amp = p['amp'] * DEG
    om = [TAU * (p['k'] + i) / p['cycle'] for i in range(N)]
    cols = [palette(p['palette'], i / N) for i in range(N)]
    trails = [[] for _ in range(N)]
    sign = [1] * N
    t = 0
    pivot_y = cy - 520; max_l = 980
    # длина маятника ∝ 1/ω² — визуально как у настоящих
    L = [max_l * (om[0] / w) ** 2 for w in om]

    def pos(i):
        th = amp * math.cos(om[i] * t)
        if p['view'] == 'top':
            y = cy - 480 + (i / (N - 1)) * 960
            return (cx + (th / (amp or 1e-3)) * 420, y, cx, y)
        if p['view'] == 'circle':
            a = (i / N) * TAU - math.pi / 2; rr = 300 + (th / (amp or 1e-3)) * 150
            return (cx + math.cos(a) * rr, cy + math.sin(a) * rr, cx + math.cos(a) * 300, cy + math.sin(a) * 300)
        sx = cx + (i - (N - 1) / 2) * min(48, 900 / N)
        return (sx + math.sin(th) * L[i] * 0.55, pivot_y + math.cos(th) * L[i], sx, pivot_y)
    sim = Sim()

    def step(h):
        nonlocal t
        t += h
        for i in range(N):
            s = 1 if math.sin(om[i] * t) >= 0 else -1
            if s != sign[i]:
                sign[i] = s
                if p['notes']:
                    api.sound('note', {'i': i, 'v': 0.35})
        sim.finished = t >= p['cycle']

    def render(g):
        if p['view'] == 'side':
            g.line(cx - 470, pivot_y, cx + 470, pivot_y, 'rgba(255,255,255,0.6)', 6, cap='round')
        for i in range(N):
            x, y, px, py = pos(i)
            if p['trail']:
                tr = trails[i]
                tr.extend([x, y])
                if len(tr) > 40:
                    del tr[:2]
                m = len(tr)
                g.lighter(True)  # шлейф сложением, как в canvas
                for k in range(2, m, 2):
                    g.set_alpha((k / m) * 0.4)
                    g.line(tr[k - 2], tr[k - 1], tr[k], tr[k + 1], cols[i], p['bobR'] * 1.4 * (k / m), cap='round')
                g.lighter(False)
                g.set_alpha(1)
            if p['strings'] and p['view'] != 'top':
                g.line(px, py, x, y, 'rgba(255,255,255,0.25)', 2, cap='round')
            if p['view'] == 'top':
                g.line(cx - 440, y, cx + 440, y, 'rgba(255,255,255,0.12)', 2, cap='round')
            g.circle(x, y, p['bobR'], fill=cols[i])
            g.circle(x - p['bobR'] * 0.3, y - p['bobR'] * 0.3, p['bobR'] * 0.3, fill='rgba(255,255,255,0.7)')

    def stats():
        return [['Цикл', str(js_round((t / p['cycle']) * 100)) + '%']]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


PENDULUM = {
    'id': 'pendulum',
    'cat': 'art',
    'isNew': True,
    'title': 'Волна маятников',
    'desc': 'Ряд маятников разной длины: они расходятся в змейку, хаос и снова сходятся в одну линию.',
    'params': [
        {'key': 'n', 'label': 'Маятников', 'type': 'range', 'min': 6, 'max': 40, 'step': 1, 'def': 18, 'rand': [12, 30]},
        {'key': 'cycle', 'label': 'Полный цикл', 'type': 'range', 'min': 10, 'max': 120, 'step': 1, 'def': 40, 'unit': 'с', 'rand': [25, 60]},
        {'key': 'k', 'label': 'Колебаний у самого длинного', 'type': 'range', 'min': 5, 'max': 60, 'step': 1, 'def': 20, 'rand': [12, 35]},
        {'key': 'amp', 'label': 'Размах', 'type': 'range', 'min': 5, 'max': 60, 'step': 1, 'def': 28, 'unit': '°', 'rand': [18, 40]},
        {'key': 'view', 'label': 'Вид', 'type': 'select', 'def': 'side', 'options': [['side', 'Сбоку'], ['top', 'Сверху (змейка)'], ['circle', 'По кругу']]},
        {'key': 'bobR', 'label': 'Размер грузиков', 'type': 'range', 'min': 6, 'max': 30, 'step': 1, 'def': 15, 'rand': [10, 20]},
        {'key': 'palette', 'label': 'Палитра', 'type': 'select', 'def': 'rainbow', 'options': PALETTE_OPTIONS},
        {'key': 'trail', 'label': 'Шлейф', 'type': 'toggle', 'def': True},
        {'key': 'notes', 'label': 'Нота при проходе центра', 'type': 'toggle', 'def': True},
        {'key': 'strings', 'label': 'Показывать нити', 'type': 'toggle', 'def': True},
    ],
    'create': pendulum_create,
}
