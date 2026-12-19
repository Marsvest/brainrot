# Гонка шариков: порция src/presets/race.js.
import math
from engine.stage import Sim
from engine.physics import TAU, DEG, collide_circle_point, collide_segment, collide_rot_segment, collide_all, clamp_speed
from presets.common import banner

RACERS = [
    ['Красный', '#ff3b3b'], ['Синий', '#3b82ff'], ['Зелёный', '#22e06b'], ['Жёлтый', '#ffd60a'],
    ['Розовый', '#ff4fd8'], ['Бирюзовый', '#22e5e5'], ['Оранжевый', '#ff8a1f'], ['Фиолетовый', '#a46bff'],
    ['Белый', '#f5f5f5'], ['Лаймовый', '#b6ff3b'], ['Коралловый', '#ff7a7a'], ['Небесный', '#7ac8ff'],
]


def race_create(p, api):
    cx, cy, rng, fx = api.cx, api.cy, api.rng, api.fx
    W = p['width']; top = cy - 560; bottom = cy + 500; xl = cx - W / 2; xr = cx + W / 2
    rows = round(p['rows']); row_h = (bottom - top - 120) / rows
    spinners = []; pegs = []
    for i in range(rows):
        y = top + 120 + row_h * (i + 0.5)
        if i % 2 == 0:
            n = max(2, math.floor(W / (p['blade'] * 2.6)))
            for j in range(n):
                x = xl + (W * (j + 0.5)) / n + (0 if i % 4 else 0)
                spinners.append({'x': x, 'y': y, 'len': p['blade'], 'a': rng() * TAU,
                                 'w': (1 if j % 2 else -1) * p['spin'] * DEG * rng.range(0.8, 1.2)})
        else:
            n = max(3, math.floor(W / 70))
            for j in range(n):
                pegs.append({'x': xl + (W * (j + (0.5 if i % 4 == 1 else 0.25))) / n + 20,
                             'y': y + rng.range(-row_h * 0.25, row_h * 0.25), 'r': 9})
    balls = []
    n = round(p['racers'])
    # shortcut: порядок цветов старта не совпадает с JS (компаратор sort() у V8 не воспроизводится), влияет только на раскраску
    order = sorted(range(n), key=lambda _: rng() - 0.5)
    for k, ci in enumerate(order):
        balls.append({'x': cx + (k - (n - 1) / 2) * (p['ballR'] * 2.4), 'y': top + 40,
                      'vx': rng.range(-40, 40), 'vy': 0, 'r': p['ballR'],
                      'name': RACERS[ci][0], 'c': RACERS[ci][1], 'lap': 1, 'done': False, 'trail': []})
    t = 0; finished = []; done_t = -1; gate_flash = 0
    sim = Sim()

    def step(h):
        nonlocal t, done_t, gate_flash
        t += h
        gate_flash = max(0, gate_flash - h * 3)
        for s in spinners:
            s['a'] += s['w'] * h
        sub = 3; hh = h / sub
        for st in range(sub):
            for b in balls:
                if b['done']:
                    continue
                b['vy'] += p['gravity'] * hh
                b['x'] += b['vx'] * hh; b['y'] += b['vy'] * hh
                for s in spinners:
                    if abs(b['y'] - s['y']) > s['len'] + b['r'] + 6 or abs(b['x'] - s['x']) > s['len'] + b['r'] + 6:
                        continue
                    c = math.cos(s['a']) * s['len']; sn = math.sin(s['a']) * s['len']
                    imp = collide_rot_segment(b, s['x'] - c, s['y'] - sn, s['x'] + c, s['y'] + sn,
                                              6, s['x'], s['y'], s['w'], p['bounce'])
                    if imp > 150:
                        api.sound('tick', {'i': 4, 'v': 0.5})
                for pg in pegs:
                    if abs(b['y'] - pg['y']) > 40:
                        continue
                    if collide_circle_point(b, pg['x'], pg['y'], pg['r'], 0, 0, p['bounce']) > 150:
                        api.sound('tick', {'i': 7, 'v': 0.4})
                collide_segment(b, xl, top - 200, xl, bottom + 60, 4, 0.8)
                collide_segment(b, xr, top - 200, xr, bottom + 60, 4, 0.8)
                if abs(b['vx']) + abs(b['vy']) < 30:
                    b['vx'] += rng.range(-60, 60)
                clamp_speed(b, 0, 2000)
            collide_all([b for b in balls if not b['done']], p['ballR'], 0.8)
        for b in balls:
            if b['done']:
                continue
            b['trail'].extend([b['x'], b['y']])
            if len(b['trail']) > 24:
                del b['trail'][:2]
            if b['y'] > bottom:
                if b['lap'] < p['laps']:
                    b['lap'] += 1; b['y'] = top + 20; b['trail'].clear(); b['vy'] *= 0.3
                    fx.burst(rng, b['x'], bottom, 10, {'speed': 200, 'life': 0.5, 'size': 5, 'color': b['c'], 'kind': 2})
                else:
                    b['done'] = True; finished.append(b); gate_flash = 1
                    fx.burst(rng, b['x'], bottom, 120 if len(finished) == 1 else 20,
                             {'speed': 700 if len(finished) == 1 else 250, 'life': 1.2, 'size': 6,
                              'color': b['c'], 'kind': 2, 'g': 400})
                    if len(finished) == 1:
                        api.sound('boom'); api.shake(14)
                    else:
                        api.sound('note', {'i': 10 - len(finished)})
                    if len(finished) == len(balls):
                        done_t = t
        # три призёра есть — заканчиваем, не дожидаясь отстающих
        if done_t < 0 and len(finished) >= min(3, len(balls)):
            done_t = t
        if t > 90 and done_t < 0:
            done_t = t
        sim.finished = done_t >= 0 and t - done_t > 3.5

    def render(g):
        g.line(xl, top - 40, xl, bottom + 30, p['wallColor'], 6, cap='round')
        g.line(xr, top - 40, xr, bottom + 30, p['wallColor'], 6, cap='round')
        # финиш — шахматная лента
        sq = 24
        k = 0
        x = xl
        while x < xr:
            for r in range(2):
                col = '#111' if (k + r) % 2 else ('#ffd60a' if gate_flash > 0 else '#fff')
                g.rect(x, bottom + 8 + r * sq * 0.5, min(sq, xr - x), sq * 0.5, fill=col)
            x += sq
            k += 1
        for s in spinners:
            c = math.cos(s['a']) * s['len']; sn = math.sin(s['a']) * s['len']
            g.line(s['x'] - c, s['y'] - sn, s['x'] + c, s['y'] + sn, p['wallColor'], 12, cap='round')
        for s in spinners:
            g.circle(s['x'], s['y'], 9, fill=p['wallColor'])
        for pg in pegs:
            g.circle(pg['x'], pg['y'], pg['r'], fill=p['wallColor'])
        for b in balls:
            if b['done']:
                continue
            tr = b['trail']; m = len(tr)
            g.lighter(True)  # шлейф сложением, как в canvas
            for k in range(2, m, 2):
                g.set_alpha((k / m) * 0.4)
                g.line(tr[k - 2], tr[k - 1], tr[k], tr[k + 1], b['c'], b['r'] * 1.6 * (k / m), cap='round')
            g.lighter(False)
            g.set_alpha(1)
            g.circle(b['x'], b['y'], b['r'], fill=b['c'], stroke='#000', width=2)
        if p['names']:
            for b in balls:
                if not b['done']:
                    g.text(b['x'], b['y'] - b['r'] - 6, b['name'], 26, b['c'], weight=800, anchor='ms')
        # таблица финиша: медали (🥇🥈🥉 в JS) — нарисованные кружки с местом
        for i, b in enumerate(finished[:3]):
            g.rect(xl + 10, top - 150 + i * 44, 300, 40, fill='rgba(0,0,0,0.6)')
            my = top - 130 + i * 44
            g.circle(xl + 36, my, 14, fill=('#f7c948', '#cfd6de', '#d9955b')[i], stroke='#7a5a16', width=2)
            g.text(xl + 36, my + 1, str(i + 1), 18, '#5a4000', weight=900, anchor='mm')
            g.text(xl + 60, my, b['name'], 30, b['c'], weight=800, anchor='lm')
        if done_t >= 0 and finished:
            banner(g, cx, cy, f'{finished[0]["name"].upper()} ПОБЕДИЛ!', finished[0]['c'])

    def stats():
        live = [b for b in balls if not b['done']]
        if finished:
            lead = finished[0]
        elif live:
            lead = live[0]
            for b in live[1:]:
                if b['lap'] * 1e4 + b['y'] > lead['lap'] * 1e4 + lead['y']:
                    lead = b
        else:
            lead = None
        return [['Лидер', lead['name'] if lead else '—'], ['Финиш', f'{len(finished)}/{len(balls)}']]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


RACE = {
    'id': 'race',
    'cat': 'battle',
    'isNew': True,
    'title': 'Гонка шариков',
    'desc': 'Цветные шарики несутся вниз сквозь крутящиеся лопасти и гвоздики. Кто первым пересечёт финиш?',
    'params': [
        {'key': 'racers', 'label': 'Участников', 'type': 'range', 'min': 2, 'max': 12, 'step': 1, 'def': 8, 'rand': [4, 10]},
        {'key': 'rows', 'label': 'Рядов препятствий', 'type': 'range', 'min': 3, 'max': 10, 'step': 1, 'def': 6, 'rand': [4, 8]},
        {'key': 'width', 'label': 'Ширина трассы', 'type': 'range', 'min': 500, 'max': 1000, 'step': 10, 'def': 860},
        {'key': 'spin', 'label': 'Скорость лопастей', 'type': 'range', 'min': 0, 'max': 360, 'step': 5, 'def': 120, 'unit': '°/с', 'rand': [60, 220]},
        {'key': 'blade', 'label': 'Длина лопастей', 'type': 'range', 'min': 40, 'max': 200, 'step': 1, 'def': 110, 'rand': [70, 150]},
        {'key': 'ballR', 'label': 'Размер шариков', 'type': 'range', 'min': 8, 'max': 26, 'step': 1, 'def': 16, 'rand': [12, 20]},
        {'key': 'gravity', 'label': 'Гравитация', 'type': 'range', 'min': 300, 'max': 2500, 'step': 10, 'def': 900, 'rand': [600, 1300]},
        {'key': 'bounce', 'label': 'Упругость', 'type': 'range', 'min': 0.3, 'max': 1, 'step': 0.01, 'def': 0.7},
        {'key': 'laps', 'label': 'Кругов (трасса повторяется)', 'type': 'range', 'min': 1, 'max': 5, 'step': 1, 'def': 2, 'rand': [1, 3]},
        {'key': 'names', 'label': 'Подписи цветов', 'type': 'toggle', 'def': True},
        {'key': 'wallColor', 'label': 'Цвет препятствий', 'type': 'color', 'def': '#e6f0b8'},
    ],
    'create': race_create,
}
