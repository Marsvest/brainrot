# Плинко: порция src/presets/plinko.js.
import math
from engine.stage import Sim
from engine.physics import collide_circle_point, collide_segment, collide_all, clamp_speed
from engine.color import palette, PALETTE_OPTIONS, mix
from presets.common import js_round

MULTS = ['x0.2', 'x0.5', 'x1', 'x2', 'x3', 'x5', 'x10', 'x25', 'x50', 'x100', 'x250', 'x1000']

def plinko_create(p, api):
    cx, cy, rng, fx = api.cx, api.cy, api.rng, api.fx
    rows = js_round(p['rows']); sp = p['spacing']; rh = sp * 0.866
    total_h = rows * rh + 150
    top = cy - total_h / 2 + 30
    pegs = []
    for i in range(rows):
        n = i + 3
        row = [{'x': cx + (j - (n - 1) / 2) * sp, 'y': top + i * rh, 'f': 0} for j in range(n)]
        pegs.append(row)
    last = pegs[rows - 1]
    bin_top = top + (rows - 1) * rh + rh * 0.6; bin_h = 120
    nb = len(last) - 1
    bins = []
    for k in range(nb):
        dist = abs(k - (nb - 1) / 2) / ((nb - 1) / 2)
        mi = min(len(MULTS) - 1, js_round(dist * min(len(MULTS) - 1, nb / 2 + 2)))
        bins.append({'x0': last[k]['x'], 'x1': last[k + 1]['x'], 'n': 0, 'f': 0,
                     'label': MULTS[mi], 'color': mix(p['cold'], p['hot'], dist ** 1.3)})
    walls = []
    for b in last:
        walls.append([b['x'], bin_top, b['x'], bin_top + bin_h])
    walls.append([last[0]['x'], bin_top + bin_h, last[nb]['x'], bin_top + bin_h])
    # боковые стенки пирамиды, чтобы шарики не улетали
    l0 = pegs[0][0]; r0 = pegs[0][2]
    walls.append([l0['x'] - sp * 0.9, top - sp * 1.2, last[0]['x'] - sp * 0.4, bin_top])
    walls.append([r0['x'] + sp * 0.9, top - sp * 1.2, last[nb]['x'] + sp * 0.4, bin_top])
    balls = []
    t = 0; acc = 0; dropped = 0; landed = 0; best = ''; done_t = -1

    def spawn():
        nonlocal dropped
        balls.append({'x': cx + rng.range(-sp * 0.3, sp * 0.3), 'y': top - sp * 0.9,
                      'vx': rng.range(-30, 30), 'vy': 0, 'r': p['ballR'],
                      'c': palette(p['palette'], dropped * 0.013), 'age': 0})
        dropped += 1

    sim = Sim()

    def step(h):
        nonlocal t, acc, dropped, landed, best, done_t
        t += h
        acc += h
        while acc >= p['every'] and dropped < p['total']:
            acc -= p['every']
            spawn()
        for r in pegs:
            for g in r:
                g['f'] = max(0, g['f'] - h * 4)
        for b in bins:
            b['f'] = max(0, b['f'] - h * 3)
        sub = 2; hh = h / sub
        for s in range(sub):
            for b in balls:
                b['vy'] += p['gravity'] * hh
                b['x'] += b['vx'] * hh; b['y'] += b['vy'] * hh
                ri = js_round((b['y'] - top) / rh)
                for i in range(max(0, ri - 1), min(rows - 1, ri + 1) + 1):
                    row = pegs[i]
                    j0 = js_round((b['x'] - row[0]['x']) / sp)
                    for j in range(max(0, j0 - 1), min(len(row) - 1, j0 + 1) + 1):
                        g = row[j]
                        imp = collide_circle_point(b, g['x'], g['y'], p['pegR'], 0, 0, p['bounce'])
                        if imp > 60:
                            g['f'] = 1
                            b['vx'] += rng.range(-25, 25)
                            if len(balls) < 40:
                                api.sound('tick', {'i': i % 10, 'v': 0.5})
                for w in walls:
                    collide_segment(b, w[0], w[1], w[2], w[3], 2, 0.3)
                if abs(b['vx']) + abs(b['vy']) < 25:
                    b['vx'] += rng.range(-80, 80)
                clamp_speed(b, 0, 2500)
            if p['collide']:
                collide_all(balls, p['ballR'], 0.3)
        i = len(balls) - 1
        while i >= 0:
            b = balls[i]
            b['age'] += h
            if b['age'] > 15:
                balls.pop(i); landed += 1
                i -= 1
                continue
            if b['y'] > bin_top + bin_h * 0.35:
                k = next((ki for ki, bn in enumerate(bins) if b['x'] >= bn['x0'] and b['x'] < bn['x1']), -1)
                if k < 0:
                    k = 0 if b['x'] < cx else nb - 1
                bn = bins[k]
                bn['n'] += 1; bn['f'] = 1; landed += 1
                if not best or MULTS.index(bn['label']) > MULTS.index(best):
                    best = bn['label']
                fx.burst(rng, b['x'], b['y'], 8, {'speed': 220, 'life': 0.5, 'size': 5,
                                                  'color': bn['color'], 'kind': 2, 'g': 500})
                api.sound('note', {'i': int(abs(k - (nb - 1) / 2)), 'v': 0.5})
                balls.pop(i)
            i -= 1
        if done_t < 0 and dropped >= p['total'] and not balls:
            done_t = t
        sim.finished = done_t >= 0 and t - done_t > 2.5

    def render(g):
        max_n = max([1] + [b['n'] for b in bins])
        for b in bins:
            w = b['x1'] - b['x0']
            hh = (b['n'] / max_n) * 220
            g.set_alpha(0.25)
            g.rect(b['x0'] + 4, bin_top + bin_h + 10, w - 8, hh, fill=b['color'])
            g.set_alpha(1)
            bh = 40; by = bin_top + bin_h - bh - 4 - b['f'] * 8
            g.round_rect(b['x0'] + 4, by, w - 8, bh, 8, fill='#fff' if b['f'] > 0 else b['color'])
            g.text((b['x0'] + b['x1']) / 2, by + bh / 2 + 1, b['label'],
                   min(22, w * 0.3), '#111', weight=800, anchor='mm')
            if b['n']:
                g.text((b['x0'] + b['x1']) / 2, bin_top + bin_h + 30, str(b['n']), 18, '#fff',
                       weight=700, anchor='mm')
        for w in walls[:len(walls) - 2]:
            g.line(w[0], w[1], w[2], w[3], 'rgba(255,255,255,0.5)', 3)
        for r in pegs:
            for pg in r:
                col = mix(p['pegColor'], p['cold'], pg['f']) if pg['f'] > 0 else p['pegColor']
                g.circle(pg['x'], pg['y'], p['pegR'] * (1 + pg['f'] * 0.5), fill=col)
        for b in balls:
            g.circle(b['x'], b['y'], b['r'], fill=b['c'])

    def stats():
        return [['Упало', f'{landed}/{p["total"]}'], ['Лучший', best or '—']]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim

PLINKO = {
    'id': 'plinko', 'cat': 'multiply', 'isNew': True,
    'title': 'Плинко',
    'desc': 'Доска Гальтона: шарики сыплются сквозь гвоздики в лузы с множителями. Собирается колокол распределения.',
    'params': [
        {'key': 'rows', 'label': 'Рядов гвоздиков', 'type': 'range', 'min': 6, 'max': 18, 'step': 1, 'def': 12, 'rand': [8, 16]},
        {'key': 'spacing', 'label': 'Шаг гвоздиков', 'type': 'range', 'min': 36, 'max': 80, 'step': 1, 'def': 58, 'rand': [44, 70]},
        {'key': 'pegR', 'label': 'Размер гвоздиков', 'type': 'range', 'min': 3, 'max': 12, 'step': 0.5, 'def': 6, 'rand': [4, 9]},
        {'key': 'ballR', 'label': 'Размер шариков', 'type': 'range', 'min': 4, 'max': 14, 'step': 0.5, 'def': 9, 'rand': [6, 12]},
        {'key': 'every', 'label': 'Новый шарик каждые', 'type': 'range', 'min': 0.03, 'max': 1, 'step': 0.01, 'def': 0.18, 'unit': 'с', 'rand': [0.06, 0.4]},
        {'key': 'total', 'label': 'Всего шариков', 'type': 'range', 'min': 20, 'max': 1000, 'step': 10, 'def': 300, 'rand': [150, 500]},
        {'key': 'gravity', 'label': 'Гравитация', 'type': 'range', 'min': 500, 'max': 3000, 'step': 10, 'def': 1500, 'rand': [1000, 2200]},
        {'key': 'bounce', 'label': 'Упругость', 'type': 'range', 'min': 0.2, 'max': 0.9, 'step': 0.01, 'def': 0.5, 'rand': [0.35, 0.7]},
        {'key': 'palette', 'label': 'Цвета шариков', 'type': 'select', 'def': 'rainbow', 'options': PALETTE_OPTIONS},
        {'key': 'collide', 'label': 'Шарики толкаются', 'type': 'toggle', 'def': True},
        {'key': 'pegColor', 'label': 'Цвет гвоздиков', 'type': 'color', 'def': '#ffffff'},
        {'key': 'hot', 'label': 'Цвет крайних луз', 'type': 'color', 'def': '#ff2d55'},
        {'key': 'cold', 'label': 'Цвет центральных луз', 'type': 'color', 'def': '#ffd60a'},
    ],
    'create': plinko_create,
}
