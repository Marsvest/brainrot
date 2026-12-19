# Ловушки-размножители: порция src/presets/traps.js.
import math
from engine.stage import Sim
from engine.physics import TAU, DEG, collide_arc, contain_in_circle, clamp_speed
from engine.color import hsl_to_hex
from presets.common import banner, js_round, round_arc


def traps_create(p, api):
    cx, cy, rng, fx = api.cx, api.cy, api.rng, api.fx
    A = p['radius']; tr = A * p['trapSize']; half = p['thick'] / 2
    gap = max(p['gap'] * DEG, (p['ballR'] * 3 + p['thick']) / tr)
    omega = p['spin'] * DEG
    traps = [{'x': cx - tr, 'y': cy, 'dir': 1, 'base': 0, 'col': '#ff4fa3'},
             {'x': cx + tr, 'y': cy, 'dir': -1, 'base': math.pi, 'col': '#3ec9ff'}]
    balls = []
    t = 0; created = 0; done_t = -1; flash = [0, 0]

    def mk(x, y, vx, vy, hue, side):
        nonlocal created
        balls.append({'x': x, 'y': y, 'vx': vx, 'vy': vy, 'r': p['ballR'], 'inT': 0, 'hue': hue, 'side': side})
        created += 1

    for i in range(p['count']):
        a = rng() * TAU; s = rng.range(300, 600)
        mk(traps[0]['x'] + rng.range(-20, 20), traps[0]['y'] + rng.range(-20, 20),
           math.cos(a) * s, math.sin(a) * s, rng() * 360, 0)

    def color(b):
        return (p['ballColor'] if p['colors'] == 'mono'
                else traps[b['side']]['col'] if p['colors'] == 'duo' else hsl_to_hex(b['hue'], 95, 60))
    sim = Sim()

    def step(h):
        nonlocal t, done_t
        t += h
        flash[0] = max(0, flash[0] - h * 4); flash[1] = max(0, flash[1] - h * 4)
        n = len(balls)
        for i in range(n):
            b = balls[i]
            b['vy'] += p['gravity'] * h
            b['x'] += b['vx'] * h; b['y'] += b['vy'] * h
            inside = -1
            for k in range(2):
                tp = traps[k]
                gc = tp['base'] + tp['dir'] * omega * t
                collide_arc(b, tp['x'], tp['y'], tr, half, gc + gap / 2, TAU - gap, tp['dir'] * omega, 1)
                if math.hypot(b['x'] - tp['x'], b['y'] - tp['y']) < tr - half - b['r'] * 0.5:
                    inside = k
            if contain_in_circle(b, cx, cy, A - half, 1) > 50 and i < 40:
                api.sound('tick', {'i': 2, 'v': 0.4})
            clamp_speed(b, p['speed'], 2200)
            if inside >= 0:
                b['inT'] += h
                if b['inT'] >= p['interval']:
                    b['inT'] = 0
                    if len(balls) < p['limit']:
                        a = rng() * TAU; s = math.hypot(b['vx'], b['vy'])
                        mk(b['x'], b['y'], math.cos(a) * s, math.sin(a) * s, (b['hue'] + 25 + rng() * 20) % 360, inside)
                        flash[inside] = 1
                        api.sound('clone', {'i': created % 15})
                        if len(balls) < 400:
                            fx.burst(rng, b['x'], b['y'], 5, {'speed': 140, 'life': 0.4, 'size': 4,
                                                              'color': color(b), 'kind': 2})
                    elif done_t < 0:
                        done_t = t
            else:
                b['inT'] = 0
        sim.finished = done_t >= 0 and t - done_t > 2.5

    def render(g):
        g.circle(cx, cy, A, stroke=p['lineColor'], width=p['thick'])
        for k, tp in enumerate(traps):
            gc = tp['base'] + tp['dir'] * omega * t
            a0 = gc + gap / 2
            round_arc(g, tp['x'], tp['y'], tr, a0, a0 + TAU - gap, p['lineColor'], p['thick'])
            if flash[k] > 0:
                g.set_alpha(flash[k])
                round_arc(g, tp['x'], tp['y'], tr, a0, a0 + TAU - gap, '#fff', p['thick'])
                g.set_alpha(1)
        # шарики: группируем по цвету — так hslToHex считается один раз на оттенок
        buckets = {}
        for b in balls:
            c = hsl_to_hex(js_round(b['hue'] / 12) * 12, 95, 60) if p['colors'] == 'rainbow' else color(b)
            buckets.setdefault(c, []).append(b)
        for c, arr in buckets.items():
            for b in arr:
                g.circle(b['x'], b['y'], b['r'], fill=c)
        if done_t >= 0:
            banner(g, cx, cy - A - 70, 'МАКСИМУМ!', '#a78bfa')

    def stats():
        return [['Шариков', len(balls)], ['Лимит', p['limit']]]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


TRAPS = {
    'id': 'traps',
    'title': 'Ловушки-размножители',
    'desc': 'Две ловушки на общей оси крутятся навстречу; зажатый между ними шарик размножается.',
    'params': [
        {'key': 'count', 'label': 'Шариков в начале', 'type': 'range', 'min': 1, 'max': 10, 'step': 1, 'def': 1, 'rand': [1, 3]},
        {'key': 'interval', 'label': 'Время до размножения', 'type': 'range', 'min': 0.1, 'max': 3, 'step': 0.1, 'def': 0.8, 'unit': 'с', 'rand': [0.4, 1.4]},
        {'key': 'limit', 'label': 'Лимит шариков', 'type': 'range', 'min': 50, 'max': 1500, 'step': 10, 'def': 700, 'rand': [300, 1000]},
        {'key': 'gap', 'label': 'Проход ловушки', 'type': 'range', 'min': 30, 'max': 160, 'step': 1, 'def': 70, 'unit': '°', 'rand': [45, 110]},
        {'key': 'colors', 'label': 'Цвета шариков', 'type': 'select', 'def': 'rainbow', 'options': [['rainbow', 'Радуга'], ['mono', 'Один цвет'], ['duo', 'По ловушкам']]},
        {'key': 'radius', 'label': 'Радиус арены', 'type': 'range', 'min': 250, 'max': 520, 'step': 1, 'def': 420, 'rand': [360, 480]},
        {'key': 'trapSize', 'label': 'Размер ловушек', 'type': 'range', 'min': 0.3, 'max': 0.5, 'step': 0.01, 'def': 0.42},
        {'key': 'spin', 'label': 'Скорость ловушек', 'type': 'range', 'min': 10, 'max': 300, 'step': 1, 'def': 90, 'unit': '°/с', 'rand': [40, 180]},
        {'key': 'gravity', 'label': 'Гравитация', 'type': 'range', 'min': 0, 'max': 2000, 'step': 10, 'def': 700, 'rand': [300, 1200]},
        {'key': 'ballR', 'label': 'Размер шариков', 'type': 'range', 'min': 3, 'max': 20, 'step': 1, 'def': 7, 'rand': [5, 10]},
        {'key': 'speed', 'label': 'Мин. скорость', 'type': 'range', 'min': 100, 'max': 1200, 'step': 10, 'def': 420},
        {'key': 'thick', 'label': 'Толщина линий', 'type': 'range', 'min': 2, 'max': 16, 'step': 1, 'def': 7},
        {'key': 'lineColor', 'label': 'Цвет ловушек', 'type': 'color', 'def': '#e6f0b8'},
        {'key': 'ballColor', 'label': 'Цвет шариков', 'type': 'color', 'def': '#33e6a0'},
    ],
    'create': traps_create,
}
