# Битва красок: порция src/presets/paintWar.js.
import math
from engine.stage import Sim
from engine.physics import TAU
from engine.color import hex_to_rgb, mix
from presets.common import js_round

TEAM_SETS = {
    'classic': [['Ночь', '#1b1f3b', '#9fb4ff'], ['День', '#d6cfb8', '#1b1f3b'], ['Закат', '#ff5a36', '#2a0d00'], ['Мята', '#2ee6a6', '#00281b']],
    'neon': [['Розовые', '#ff2fa0', '#ffffff'], ['Голубые', '#22d3ee', '#002b33'], ['Лайм', '#a3ff12', '#1a2b00'], ['Фиолет', '#8b5cf6', '#ffffff']],
    'candy': [['Клубника', '#ff6b9a', '#ffffff'], ['Черника', '#5b6cff', '#ffffff'], ['Лимон', '#ffe14d', '#3b2f00'], ['Мята', '#5ff2c4', '#003325']],
}


def paint_create(p, api):
    cx, cy, rng, fx = api.cx, api.cy, api.rng, api.fx
    n = round(p['grid']); S = p['size']; cs = S / n; x0 = cx - S / 2; y0 = cy - S / 2
    T = round(p['teams'])
    teams = [{'name': nm, 'c': c, 'bc': bc, 'rgb': hex_to_rgb(c)} for nm, c, bc in TEAM_SETS[p['set']][:T]]
    cells = [0] * (n * n)
    for y in range(n):
        for x in range(n):
            if T == 2:
                k = 0 if x < n / 2 else 1
            elif T == 3:
                a = (math.atan2(y - n / 2 + 0.5, x - n / 2 + 0.5) + math.pi) / TAU
                k = int(a * 3) % 3
            else:
                k = (0 if x < n / 2 else 1) + (0 if y < n / 2 else 2)
            cells[y * n + x] = k
    counts = [0] * T
    for c in cells:
        counts[c] += 1
    balls = []
    r = cs * p['ballK']
    for k in range(T):
        for j in range(p['perTeam']):
            # шарик стартует в своей зоне
            x = y = 0; tries = 0
            while True:
                x = rng() * n; y = rng() * n; tries += 1
                if not (cells[int(y) * n + int(x)] != k and tries < 500):
                    break
            a = rng() * TAU
            balls.append({'team': k, 'x': x0 + x * cs, 'y': y0 + y * cs,
                          'vx': math.cos(a) * p['speed'], 'vy': math.sin(a) * p['speed']})
    flash = [0.0] * (n * n)
    t = 0; flips = 0
    dirs = [(math.cos((i * TAU) / 8), math.sin((i * TAU) / 8)) for i in range(8)]
    sim = Sim()

    def step(h):
        nonlocal t, flips
        t += h
        for i in range(len(flash)):
            if flash[i] > 0:
                flash[i] = max(0, flash[i] - h * 3)
        sub = max(1, math.ceil((p['speed'] * h) / (cs * 0.4))); hh = h / sub
        for s in range(sub):
            for b in balls:
                b['x'] += b['vx'] * hh; b['y'] += b['vy'] * hh
                for dx, dy in dirs:
                    px = b['x'] + dx * r; py = b['y'] + dy * r
                    gx = int((px - x0) / cs); gy = int((py - y0) / cs)
                    if gx < 0 or gy < 0 or gx >= n or gy >= n:
                        continue
                    idx = gy * n + gx
                    if cells[idx] != b['team']:
                        counts[cells[idx]] -= 1; counts[b['team']] += 1
                        cells[idx] = b['team']; flash[idx] = 1; flips += 1
                        if abs(dx) > abs(dy):
                            b['vx'] = -b['vx']
                        else:
                            b['vy'] = -b['vy']
                        b['x'] += b['vx'] * hh; b['y'] += b['vy'] * hh
                        if rng() < 0.3:
                            fx.add(px, py, rng.range(-120, 120), rng.range(-120, 120),
                                   {'life': 0.4, 'size': cs * 0.3, 'color': teams[b['team']]['c'], 'kind': 0})
                        api.sound('tick', {'i': b['team'] * 3 + (flips % 3), 'v': 0.3})
                if b['x'] < x0 + r:
                    b['x'] = x0 + r; b['vx'] = abs(b['vx'])
                if b['x'] > x0 + S - r:
                    b['x'] = x0 + S - r; b['vx'] = -abs(b['vx'])
                if b['y'] < y0 + r:
                    b['y'] = y0 + r; b['vy'] = abs(b['vy'])
                if b['y'] > y0 + S - r:
                    b['y'] = y0 + S - r; b['vy'] = -abs(b['vy'])
                # крошечный случайный поворот, чтобы не залипать в циклах
                a = (rng() - 0.5) * 0.004; c = math.cos(a); sn = math.sin(a)
                b['vx'], b['vy'] = b['vx'] * c - b['vy'] * sn, b['vx'] * sn + b['vy'] * c
        sim.finished = t > p['duration']

    def render(g):
        gp = p['gapPx']
        for k in range(T):
            col = teams[k]['c']
            for i in range(n * n):
                if cells[i] == k:
                    g.rect(x0 + (i % n) * cs + gp / 2, y0 + (i // n) * cs + gp / 2, cs - gp, cs - gp, fill=col)
        for i in range(n * n):
            if flash[i] > 0:
                g.set_alpha(flash[i] * 0.6)
                g.rect(x0 + (i % n) * cs, y0 + (i // n) * cs, cs, cs, fill='#fff')
        g.set_alpha(1)
        for b in balls:
            tm = teams[b['team']]
            g.circle(b['x'], b['y'], r, fill=tm['bc'], stroke=mix(tm['c'], '#ffffff', 0.5), width=3)
        if p['scoreBar']:
            by = y0 + S + 24; bh = 34
            x = x0
            for k in range(T):
                w = (counts[k] / (n * n)) * S
                g.rect(x, by, w, bh, fill=teams[k]['c'])
                if w > 90:
                    g.text(x + w / 2, by + bh / 2 + 1, str(js_round((counts[k] / (n * n)) * 100)) + '%',
                           22, teams[k]['bc'], weight=800, anchor='mm')
                x += w
            g.stroke_rect(x0, by, S, bh, 'rgba(255,255,255,0.5)', 2)

    def stats():
        return [[tm['name'], str(js_round((counts[k] / (n * n)) * 100)) + '%'] for k, tm in enumerate(teams)]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


PAINT = {
    'id': 'paint',
    'cat': 'battle',
    'isNew': True,
    'title': 'Битва красок',
    'desc': 'Шарики захватывают клетки чужого цвета и отскакивают. Территория качается туда-сюда — кто победит?',
    'params': [
        {'key': 'teams', 'label': 'Команд', 'type': 'range', 'min': 2, 'max': 4, 'step': 1, 'def': 2, 'rand': [2, 4]},
        {'key': 'perTeam', 'label': 'Шариков в команде', 'type': 'range', 'min': 1, 'max': 4, 'step': 1, 'def': 1, 'rand': [1, 2]},
        {'key': 'grid', 'label': 'Клеток по стороне', 'type': 'range', 'min': 12, 'max': 80, 'step': 1, 'def': 36, 'rand': [20, 56]},
        {'key': 'size', 'label': 'Размер поля', 'type': 'range', 'min': 500, 'max': 1040, 'step': 10, 'def': 960},
        {'key': 'speed', 'label': 'Скорость шариков', 'type': 'range', 'min': 200, 'max': 2000, 'step': 10, 'def': 800, 'rand': [500, 1300]},
        {'key': 'ballK', 'label': 'Размер шарика', 'type': 'range', 'min': 0.3, 'max': 1.5, 'step': 0.05, 'def': 0.55, 'unit': '× клетки'},
        {'key': 'set', 'label': 'Цвета', 'type': 'select', 'def': 'classic', 'options': [['classic', 'Классика'], ['neon', 'Неон'], ['candy', 'Конфетки']]},
        {'key': 'gapPx', 'label': 'Зазор между клетками', 'type': 'range', 'min': 0, 'max': 4, 'step': 0.5, 'def': 1},
        {'key': 'duration', 'label': 'Длительность раунда', 'type': 'range', 'min': 15, 'max': 180, 'step': 5, 'def': 60, 'unit': 'с', 'rand': [40, 90]},
        {'key': 'scoreBar', 'label': 'Полоса счёта', 'type': 'toggle', 'def': True},
    ],
    'create': paint_create,
}
