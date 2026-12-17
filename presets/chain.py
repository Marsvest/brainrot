# Цепная реакция: порция src/presets/chain.js.
import math
from engine.stage import Sim
from engine.physics import TAU, DEG, collide_arc, collide_all, clamp_speed
from engine.color import palette, PALETTE_OPTIONS
from presets.common import banner, round_arc


def chain_create(p, api):
    cx, cy, rng, fx = api.cx, api.cy, api.rng, api.fx
    R = p['R']; half = p['thick'] / 2; omega = p['spin'] * DEG
    gap = max(p['gap'] * DEG, (p['ballR'] * 2.6 + p['thick']) / R)
    balls = []; out = []
    t = 0; made = 0; escapes = 0; done_t = -1; flash = 0

    def add():
        nonlocal made
        a = rng() * TAU; s = rng.range(250, 550)
        balls.append({'x': cx + rng.range(-10, 10), 'y': cy + rng.range(-10, 10),
                      'vx': math.cos(a) * s, 'vy': math.sin(a) * s, 'r': p['ballR'],
                      'c': palette(p['palette'], made * 0.0618)})
        made += 1

    add()
    sim = Sim()

    def step(h):
        nonlocal t, escapes, done_t, flash
        t += h
        flash = max(0, flash - h * 3)
        gc = -math.pi / 2 + omega * t
        sub = 2; hh = h / sub
        for s in range(sub):
            for b in balls:
                b['vy'] += p['gravity'] * hh
                b['x'] += b['vx'] * hh; b['y'] += b['vy'] * hh
                imp = collide_arc(b, cx, cy, R, half, gc + gap / 2, TAU - gap, omega, 1)
                if imp > 100 and len(balls) < 30:
                    api.sound('bounce', {'v': min(1, imp / 1500)})
                clamp_speed(b, 250, 2200)
            if p['collide']:
                collide_all(balls, p['ballR'], 0.95)
        for i in range(len(balls) - 1, -1, -1):
            b = balls[i]
            if math.hypot(b['x'] - cx, b['y'] - cy) > R + half + b['r'] + 2:
                balls.pop(i); out.append(b); escapes += 1; flash = 1
                fx.burst(rng, b['x'], b['y'], 10, {'speed': 250, 'life': 0.5, 'size': 5, 'color': b['c'], 'kind': 2})
                api.sound('clone', {'i': escapes % 12})
                if done_t < 0:
                    for k in range(p['spawn']):
                        if len(balls) < p['limit']:
                            add()
                if len(balls) >= p['limit'] and done_t < 0:
                    done_t = t
        for i in range(len(out) - 1, -1, -1):
            b = out[i]
            b['vy'] += p['gravity'] * h + 300 * h; b['x'] += b['vx'] * h; b['y'] += b['vy'] * h
            if b['y'] > 2050 or b['x'] < -60 or b['x'] > 1140:
                out.pop(i)
        if not balls and done_t < 0:
            add()
        sim.finished = done_t >= 0 and t - done_t > 2.5

    def render(g):
        gc = -math.pi / 2 + omega * t
        round_arc(g, cx, cy, R, gc + gap / 2, gc + TAU - gap / 2, p['ringColor'], p['thick'] * (1 + flash * 0.4))
        for b in out:
            g.set_alpha(0.45)
            g.circle(b['x'], b['y'], b['r'], fill=b['c'])
        g.set_alpha(1)
        for b in balls:
            g.circle(b['x'], b['y'], b['r'], fill=b['c'])
        if done_t >= 0:
            banner(g, cx, cy - R - 70, 'ПЕРЕПОЛНЕНИЕ!', '#ff4fa3')

    def stats():
        return [['Шариков', len(balls)], ['Побегов', escapes]]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


CHAIN = {
    'id': 'chain',
    'cat': 'multiply',
    'isNew': True,
    'title': 'Цепная реакция',
    'desc': 'Каждый шарик, выбравшийся из вращающегося круга, превращается в два новых в центре. Сколько их станет?',
    'params': [
        {'key': 'R', 'label': 'Радиус круга', 'type': 'range', 'min': 200, 'max': 500, 'step': 1, 'def': 400, 'rand': [320, 470]},
        {'key': 'gap', 'label': 'Размер щели', 'type': 'range', 'min': 10, 'max': 120, 'step': 1, 'def': 40, 'unit': '°', 'rand': [25, 70]},
        {'key': 'spin', 'label': 'Скорость вращения', 'type': 'range', 'min': 0, 'max': 300, 'step': 1, 'def': 70, 'unit': '°/с', 'rand': [30, 160]},
        {'key': 'spawn', 'label': 'Новых за побег', 'type': 'range', 'min': 1, 'max': 4, 'step': 1, 'def': 2},
        {'key': 'limit', 'label': 'Лимит шариков', 'type': 'range', 'min': 20, 'max': 800, 'step': 10, 'def': 300, 'rand': [150, 500]},
        {'key': 'gravity', 'label': 'Гравитация', 'type': 'range', 'min': 0, 'max': 2500, 'step': 10, 'def': 900, 'rand': [400, 1500]},
        {'key': 'ballR', 'label': 'Размер шариков', 'type': 'range', 'min': 4, 'max': 24, 'step': 1, 'def': 10, 'rand': [6, 14]},
        {'key': 'collide', 'label': 'Шарики толкаются', 'type': 'toggle', 'def': True},
        {'key': 'palette', 'label': 'Цвета', 'type': 'select', 'def': 'neon', 'options': PALETTE_OPTIONS},
        {'key': 'thick', 'label': 'Толщина круга', 'type': 'range', 'min': 3, 'max': 24, 'step': 1, 'def': 10},
        {'key': 'ringColor', 'label': 'Цвет круга', 'type': 'color', 'def': '#ffffff'},
    ],
    'create': chain_create,
}
