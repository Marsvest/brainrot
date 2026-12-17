# Растущий шарик: порция src/presets/polygon.js.
import math
from engine.stage import Sim
from engine.physics import TAU, DEG, collide_rot_segment, clamp_speed
from engine.color import hsl_to_hex
from presets.common import banner, js_round


def polygon_create(p, api):
    cx, cy, rng, fx = api.cx, api.cy, api.rng, api.fx
    n = js_round(p['sides']); R = p['size']; omega = p['spin'] * DEG * (1 if rng() < 0.5 else -1)
    apothem = R * math.cos(math.pi / n)
    balls = []
    for i in range(p['balls']):
        a = rng() * TAU; s = rng.range(400, 700)
        balls.append({'x': cx + (i - (p['balls'] - 1) / 2) * 80, 'y': cy - R * 0.2,
                      'vx': math.cos(a) * s, 'vy': math.sin(a) * s, 'r': p['ballR'],
                      'hue': p['hue'] + i * 90, 'trail': [], 'sq': 0})
    t = 0; hits = 0; popped = -1; edge_flash = [0.0] * n; last_hue = p['hue']

    def verts():
        a0 = -math.pi / 2 + omega * t
        return [(cx + math.cos(a0 + (k * TAU) / n) * R, cy + math.sin(a0 + (k * TAU) / n) * R) for k in range(n)]
    sim = Sim()

    def step(h):
        nonlocal t, hits, popped, last_hue
        t += h
        for k in range(n):
            edge_flash[k] = max(0, edge_flash[k] - h * 4)
        if popped >= 0:
            return
        v = verts()
        for b in balls:
            b['sq'] = max(0, b['sq'] - h * 6)
            sub = max(1, math.ceil((math.hypot(b['vx'], b['vy']) * h) / 4))
            hh = h / sub
            for s in range(sub):
                b['vy'] += p['gravity'] * hh
                b['x'] += b['vx'] * hh; b['y'] += b['vy'] * hh
                for k in range(n):
                    A = v[k]; B = v[(k + 1) % n]
                    imp = collide_rot_segment(b, A[0], A[1], B[0], B[1], p['thick'] / 2, cx, cy, omega, p['bounce'])
                    if imp > 60:
                        hits += 1; edge_flash[k] = 1; b['sq'] = 1
                        b['r'] = min(apothem, b['r'] + p['grow'])
                        if p['rainbow']:
                            b['hue'] = (b['hue'] + 37) % 360
                        last_hue = b['hue']
                        api.sound('note', {'i': hits, 'v': min(1, imp / 1200)})
                        fx.burst(rng, b['x'], b['y'], 8, {'speed': 200, 'life': 0.45, 'size': 5,
                                                          'color': hsl_to_hex(b['hue'], 95, 62), 'kind': 2})
                        clamp_speed(b, 420, 2600)
                # страховка от вылета
                if math.hypot(b['x'] - cx, b['y'] - cy) > R:
                    b['x'] = cx; b['y'] = cy
            if p['trail']:
                b['trail'].extend([b['x'], b['y']])
                if len(b['trail']) > 40:
                    del b['trail'][:2]
            if b['r'] >= apothem * p['fill']:
                popped = t
                api.sound('boom'); api.shake(22)
                fx.burst(rng, b['x'], b['y'], 260, {'speed': 900, 'life': 1.6, 'size': 8,
                                                    'color': lambda i: hsl_to_hex(b['hue'] + i * 3, 95, 62),
                                                    'kind': 2, 'drag': 1.2})
        sim.finished = popped >= 0 and t - popped > 1.8

    def render(g):
        v = verts()
        g.polyline(v + v[:1], hsl_to_hex(last_hue, 90, 65), p['thick'], cap='round')
        for k in range(n):
            if edge_flash[k] <= 0:
                continue
            g.set_alpha(edge_flash[k])
            g.line(v[k][0], v[k][1], v[(k + 1) % n][0], v[(k + 1) % n][1], '#fff', p['thick'], cap='round')
        g.set_alpha(1)
        if popped >= 0:
            banner(g, cx, cy, 'БАХ!', hsl_to_hex(last_hue, 95, 62))
            return
        for b in balls:
            c = hsl_to_hex(b['hue'], 95, 60)
            if p['trail'] and len(b['trail']) > 4:
                m = len(b['trail']) // 2
                for k in range(1, m):
                    g.set_alpha((k / m) * 0.5)
                    g.line(b['trail'][k * 2 - 2], b['trail'][k * 2 - 1], b['trail'][k * 2], b['trail'][k * 2 + 1],
                           c, b['r'] * 2 * (k / m), cap='round')
                g.set_alpha(1)
            g.circle(b['x'], b['y'], b['r'] * (1 + b['sq'] * 0.08), fill=c,
                     stroke='rgba(255,255,255,0.85)', width=max(2, b['r'] * 0.08))
            if b['r'] > 30:
                g.text(b['x'], b['y'] + 2, str(hits), js_round(b['r'] * 0.55), '#111', weight=900, anchor='mm')

    def stats():
        return [['Ударов', hits],
                ['Заполнено', str(js_round(max(b['r'] for b in balls) / (apothem * p['fill']) * 100)) + '%']]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


POLYGON = {
    'id': 'polygon',
    'cat': 'rings',
    'isNew': True,
    'title': 'Растущий шарик',
    'desc': 'Шарик бьётся во вращающемся многоугольнике и растёт с каждым ударом, пока не заполнит всё. Каждый удар — нота выше.',
    'params': [
        {'key': 'sides', 'label': 'Углов', 'type': 'range', 'min': 3, 'max': 10, 'step': 1, 'def': 6, 'rand': [3, 8]},
        {'key': 'size', 'label': 'Размер фигуры', 'type': 'range', 'min': 200, 'max': 500, 'step': 1, 'def': 430, 'rand': [360, 480]},
        {'key': 'spin', 'label': 'Скорость вращения', 'type': 'range', 'min': 0, 'max': 240, 'step': 1, 'def': 45, 'unit': '°/с', 'rand': [15, 120]},
        {'key': 'ballR', 'label': 'Стартовый размер', 'type': 'range', 'min': 5, 'max': 60, 'step': 1, 'def': 14, 'rand': [8, 24]},
        {'key': 'grow', 'label': 'Рост за удар', 'type': 'range', 'min': 0, 'max': 15, 'step': 0.5, 'def': 3, 'unit': 'px', 'rand': [1.5, 4]},
        {'key': 'balls', 'label': 'Шариков', 'type': 'range', 'min': 1, 'max': 4, 'step': 1, 'def': 1, 'rand': [1, 2]},
        {'key': 'gravity', 'label': 'Гравитация', 'type': 'range', 'min': 0, 'max': 2500, 'step': 10, 'def': 1100, 'rand': [500, 1800]},
        {'key': 'bounce', 'label': 'Упругость', 'type': 'range', 'min': 0.9, 'max': 1.1, 'step': 0.01, 'def': 1.0},
        {'key': 'fill', 'label': 'Лопнуть при заполнении', 'type': 'range', 'min': 0.4, 'max': 0.95, 'step': 0.01, 'def': 0.85, 'unit': '×'},
        {'key': 'hue', 'label': 'Оттенок', 'type': 'range', 'min': 0, 'max': 360, 'step': 1, 'def': 190, 'unit': '°'},
        {'key': 'rainbow', 'label': 'Менять цвет при ударе', 'type': 'toggle', 'def': True},
        {'key': 'trail', 'label': 'След', 'type': 'toggle', 'def': True},
        {'key': 'thick', 'label': 'Толщина стенок', 'type': 'range', 'min': 3, 'max': 24, 'step': 1, 'def': 10},
    ],
    'create': polygon_create,
}
