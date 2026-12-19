# Лазерные битвы: порция src/presets/lasers.js.
import math
from engine.stage import Sim
from engine.physics import TAU, DEG, mod, contain_in_circle, set_speed, ray_circle
from presets.seg_ring import SegRing
from presets.common import banner, js_round, round_arc

TEAMS = {
    'neon': ['#39ff88', '#ff2fa0', '#33c8ff', '#ffd23f', '#ff6a3d', '#b26bff'],
    'classic': ['#ff3b3b', '#3b8bff', '#3bff6e', '#ffe23b', '#ff3bf2', '#3bfff5'],
    'pastel': ['#a0ffcf', '#ffb3de', '#a8d8ff', '#fff2a8', '#ffc8a8', '#d6b8ff'],
}


def lasers_create(p, api):
    cx, cy, rng, fx = api.cx, api.cy, api.rng, api.fx
    R = p['R']; cols = TEAMS.get(p['team'], TEAMS['neon'])
    r_in = R * 0.42; r_out = R * 0.93; thick = 7
    rings = []
    NR = js_round(p['rings'])
    for i in range(NR):
        r = (r_in + r_out) / 2 if NR == 1 else r_in + ((r_out - r_in) * i) / (NR - 1)
        rings.append(SegRing(r, thick, max(8, js_round(p['segs'] * (r / r_out))),
                             (-1 if i % 2 else 1) * 10 * DEG, rng() * TAU, p['ringHP'], 7))
    fr = p['size']
    inner = (r_in - thick - fr - 4) if NR else (R - fr - 10)
    fighters = []
    for i in range(p['fighters']):
        x = y = 0; tries = 0
        while True:
            a = rng() * TAU; dd = rng() * inner * 0.75
            x = cx + math.cos(a) * dd; y = cy + math.sin(a) * dd; tries += 1
            if not (tries < 50 and any(math.hypot(o['x'] - x, o['y'] - y) < fr * 3 for o in fighters)):
                break
        a = rng() * TAU
        fighters.append({'x': x, 'y': y, 'vx': math.cos(a) * p['speed'], 'vy': math.sin(a) * p['speed'],
                         'r': fr, 'hp': p['hp'], 'color': cols[i % len(cols)], 'orb': rng() * TAU,
                         'dir': -1 if i % 2 else 1, 'acc': rng(), 'alive': True, 'hit': 0})
    beams = []
    t = 0; done_t = -1; winner = None; shots = 0

    def cast(f):
        nonlocal shots
        spread = (rng() - 0.5) * 2 * p['spread'] * DEG
        a = f['orb'] + spread
        dx = math.cos(a); dy = math.sin(a)
        ox = f['x'] + math.cos(f['orb']) * fr * 1.9; oy = f['y'] + math.sin(f['orb']) * fr * 1.9
        best = math.inf; kind = 0; target = None; seg_j = -1
        w = ray_circle(ox, oy, dx, dy, cx, cy, R)
        if w:
            best = max(0, w[1])
        for e in fighters:
            if e is f or not e['alive']:
                continue
            hit = ray_circle(ox, oy, dx, dy, e['x'], e['y'], e['r'])
            if hit and 0 < hit[0] < best:
                best = hit[0]; kind = 1; target = e
        for ring in rings:
            if not ring.count:
                continue
            hit = ray_circle(ox, oy, dx, dy, cx, cy, ring.r)
            if not hit:
                continue
            for tt in hit:
                if tt <= 0.5 or tt >= best:
                    continue
                hx = ox + dx * tt; hy = oy + dy * tt
                ang = math.atan2(hy - cy, hx - cx)
                j = ring.index(ang, t)
                if not ring.alive[j]:
                    continue
                rel = mod(ang - ring.start(j, t), TAU)
                if rel > ring.span + ring.half / ring.r:
                    continue
                best = tt; kind = 2; target = ring; seg_j = j
                break
        ex = ox + dx * best; ey = oy + dy * best
        if len(beams) < 2500:
            beams.append({'x1': ox, 'y1': oy, 'x2': ex, 'y2': ey, 'c': f['color'], 'life': p['fade']})
        shots += 1
        if kind == 1:
            target['hp'] -= 1; target['hit'] = 1
            if rng() < 0.5:
                fx.add(ex, ey, rng.range(-200, 200), rng.range(-200, 200), {'life': 0.3, 'size': 4, 'color': f['color']})
            if target['hp'] <= 0 and target['alive']:
                target['alive'] = False
                api.sound('boom'); api.shake(16)
                fx.burst(rng, target['x'], target['y'], 140, {'speed': 600, 'life': 1.3, 'size': 6,
                                                              'color': lambda i: target['color'] if i % 2 else '#fff',
                                                              'kind': 2, 'drag': 1.2})
        elif kind == 2:
            target.hp[seg_j] -= 1; target.flash[seg_j] = 1
            if target.hp[seg_j] <= 0:
                target.kill(seg_j)
                mx, my, ma = target.mid_point(seg_j, t, cx, cy)
                for k in range(8):
                    fx.add(mx, my, math.cos(ma) * rng.range(-200, 300) + rng.range(-100, 100),
                           math.sin(ma) * rng.range(-200, 300) + rng.range(-100, 100),
                           {'life': rng.range(0.4, 1), 'size': 6, 'color': p['ringColor'], 'kind': 1,
                            'rot': ma + 1.57, 'vr': rng.range(-10, 10), 'drag': 1})
                api.sound('tick', {'i': 3 + (shots % 5), 'v': 0.7}); api.shake(1.5)
    sim = Sim()

    def step(h):
        nonlocal t, done_t, winner
        t += h
        for r in rings:
            r.step(h)
        for i in range(len(beams) - 1, -1, -1):
            beams[i]['life'] -= h
            if beams[i]['life'] <= 0:
                beams.pop(i)
        live = [f for f in fighters if f['alive']]
        for f in live:
            f['hit'] = max(0, f['hit'] - h * 5)
            f['x'] += f['vx'] * h; f['y'] += f['vy'] * h
            f['orb'] += f['dir'] * p['orbit'] * DEG * h
            for ring in rings:
                ring.collide(f, cx, cy, t, 1, True, lambda j, imp: None)
            contain_in_circle(f, cx, cy, R - 3, 1)
            if done_t < 0:
                f['acc'] += p['rate'] * h
                while f['acc'] >= 1:
                    f['acc'] -= 1
                    cast(f)
                if rng() < h * 8:
                    api.sound('laser')
        for a in range(len(live)):
            for b in range(a + 1, len(live)):
                A = live[a]; B = live[b]
                dx = B['x'] - A['x']; dy = B['y'] - A['y']; dd = math.hypot(dx, dy); RR = A['r'] + B['r']
                if dd < RR and dd > 0:
                    nx = dx / dd; ny = dy / dd; ov = (RR - dd) / 2
                    A['x'] -= nx * ov; A['y'] -= ny * ov; B['x'] += nx * ov; B['y'] += ny * ov
                    vn = (B['vx'] - A['vx']) * nx + (B['vy'] - A['vy']) * ny
                    if vn < 0:
                        A['vx'] += vn * nx; A['vy'] += vn * ny; B['vx'] -= vn * nx; B['vy'] -= vn * ny
        for f in live:
            set_speed(f, p['speed'])
        if done_t < 0 and len(live) <= 1:
            done_t = t
            winner = live[0] if live else None
            if winner:
                api.sound('note', {'i': 10})
        sim.finished = done_t >= 0 and t - done_t > 2.6

    def render(g):
        g.circle(cx, cy, R, stroke=p['rimColor'], width=6)
        for r in rings:
            r.draw(g, cx, cy, t, p['ringColor'], True)
        # лучи сложением ('lighter'), как в canvas
        g.lighter(True)
        by_color = {}
        for b in beams:
            by_color.setdefault(b['c'], []).append(b)
        for c, arr in by_color.items():
            for b in arr:
                k = b['life'] / p['fade']
                g.set_alpha(0.15 + k * 0.6)
                g.line(b['x1'], b['y1'], b['x2'], b['y2'], c, 1.5 + 3.5 * k, cap='round')
        g.lighter(False)
        g.set_alpha(1)
        for f in fighters:
            if not f['alive']:
                continue
            g.set_alpha(0.25)
            g.circle(f['x'], f['y'], f['r'] * 1.9, stroke=f['color'], width=2)
            g.set_alpha(1)
            g.circle(f['x'], f['y'], f['r'], fill='#fff' if f['hit'] > 0 else '#0b0b10')
            # полоса здоровья: дуга с плоскими концами (lineCap в canvas здесь 'butt')
            round_arc(g, f['x'], f['y'], f['r'] * 0.85, -math.pi / 2,
                      -math.pi / 2 + TAU * max(0, f['hp'] / p['hp']), f['color'], max(3, f['r'] * 0.25), caps=False)
            g.circle(f['x'] + math.cos(f['orb']) * f['r'] * 1.9, f['y'] + math.sin(f['orb']) * f['r'] * 1.9,
                     f['r'] * 0.45, fill=f['color'])
            g.circle(f['x'], f['y'], f['r'] * 0.3, fill=f['color'])
        if done_t >= 0:
            banner(g, cx, cy - R - 70, 'ПОБЕДА!' if winner else 'НИЧЬЯ', winner['color'] if winner else '#fff')

    def stats():
        return [['Бойцов', sum(1 for f in fighters if f['alive'])],
                ['Сегментов', sum(r.count for r in rings)]]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


LASERS = {
    'id': 'lasers',
    'title': 'Лазерные битвы',
    'desc': 'Шарики с орбитальными пушками палят лазерами, крошат кольца и друг друга. Последний выживший побеждает.',
    'params': [
        {'key': 'fighters', 'label': 'Бойцов', 'type': 'range', 'min': 2, 'max': 6, 'step': 1, 'def': 3, 'rand': [2, 4]},
        {'key': 'R', 'label': 'Радиус арены', 'type': 'range', 'min': 250, 'max': 520, 'step': 1, 'def': 440, 'rand': [380, 500]},
        {'key': 'rings', 'label': 'Колец', 'type': 'range', 'min': 0, 'max': 12, 'step': 1, 'def': 5, 'rand': [2, 9]},
        {'key': 'segs', 'label': 'Сегментов в кольце', 'type': 'range', 'min': 8, 'max': 90, 'step': 1, 'def': 48, 'rand': [24, 70]},
        {'key': 'ringHP', 'label': 'Прочность колец', 'type': 'range', 'min': 1, 'max': 30, 'step': 1, 'def': 6, 'rand': [3, 12]},
        {'key': 'rate', 'label': 'Выстрелов в секунду', 'type': 'range', 'min': 2, 'max': 60, 'step': 1, 'def': 40, 'rand': [20, 60]},
        {'key': 'orbit', 'label': 'Скорость орбиты', 'type': 'range', 'min': 30, 'max': 900, 'step': 5, 'def': 220, 'unit': '°/с', 'rand': [100, 400]},
        {'key': 'speed', 'label': 'Скорость бойцов', 'type': 'range', 'min': 50, 'max': 900, 'step': 10, 'def': 260, 'rand': [150, 450]},
        {'key': 'size', 'label': 'Размер бойцов', 'type': 'range', 'min': 10, 'max': 45, 'step': 1, 'def': 20, 'rand': [14, 28]},
        {'key': 'hp', 'label': 'Здоровье бойцов', 'type': 'range', 'min': 10, 'max': 400, 'step': 5, 'def': 45, 'rand': [25, 90]},
        {'key': 'fade', 'label': 'Затухание лучей', 'type': 'range', 'min': 0.05, 'max': 1.5, 'step': 0.05, 'def': 0.7, 'unit': 'с'},
        {'key': 'spread', 'label': 'Разброс лучей', 'type': 'range', 'min': 0, 'max': 20, 'step': 0.5, 'def': 3, 'unit': '°'},
        {'key': 'team', 'label': 'Палитра', 'type': 'select', 'def': 'neon', 'options': [['neon', 'Неон'], ['classic', 'Классика'], ['pastel', 'Пастель']]},
        {'key': 'ringColor', 'label': 'Цвет колец', 'type': 'color', 'def': '#cdbdff'},
        {'key': 'rimColor', 'label': 'Цвет арены', 'type': 'color', 'def': '#e6f0b8'},
    ],
    'create': lasers_create,
}
