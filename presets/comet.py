# Комета в кольцах: порция src/presets/comet.js.
import math
from engine.stage import Sim
from engine.physics import TAU, DEG, collide_circle_point, contain_in_circle, set_speed
from engine.color import mix
from presets.seg_ring import SegRing
from presets.common import banner, js_round, round_arc


def comet_create(p, api):
    cx, cy, rng, fx = api.cx, api.cy, api.rng, api.fx
    N = js_round(p['rings'])
    inner_r = min(p['innerR'], p['R'] - 20)
    rings = []
    for i in range(N):
        f = 0 if N == 1 else i / (N - 1)
        r = inner_r + (p['R'] - inner_r) * f
        segs = max(6, js_round(p['segs'] * (0.6 + 0.4 * (r / p['R']))))
        ring = SegRing(r, p['thick'], segs, (-1 if i % 2 else 1) * p['spin'] * DEG, rng() * TAU, 1, 8)
        rings.append({'ring': ring, 'color': mix(p['colorIn'], p['colorOut'], f)})
    total = sum(R['ring'].n for R in rings)
    tr = max(18, inner_r * 0.32)
    comet = {'x': cx, 'y': cy - (tr + p['cometR'] + 6 if p['target'] else 0), 'vx': 0.0, 'vy': 0.0, 'r': p['cometR']}
    a0 = -math.pi / 2 + rng.range(-0.8, 0.8)
    comet['vx'] = math.cos(a0) * p['speed']; comet['vy'] = math.sin(a0) * p['speed']
    last_break = 0; t = 0; hp = p['targetHP'] if p['target'] else 0
    target_flash = 0; fire = 0; broken = 0; done_t = -1
    waves = []
    trail = []
    wall = p['R'] + p['thick'] + 30
    sim = Sim()

    def break_seg(R, j, i):
        nonlocal broken, last_break, fire
        a = R['ring'].mid_point(j, t, cx, cy)[2]
        R['ring'].kill(j); broken += 1; last_break = t
        n = js_round(6 + R['ring'].span * R['ring'].r * 0.12)
        for k in range(n):
            aa = a + (k / n - 0.5) * R['ring'].span; s = rng.range(80, 380)
            fx.add(cx + math.cos(aa) * R['ring'].r, cy + math.sin(aa) * R['ring'].r,
                   math.cos(aa) * s + rng.range(-80, 80), math.sin(aa) * s + rng.range(-80, 80), {
                       'life': rng.range(0.5, 1.3), 'size': rng.range(3, 3 + p['thick'] * 0.6),
                       'color': '#ffb347' if fire > 0 else R['color'], 'kind': 1, 'g': 300, 'drag': 0.8,
                       'rot': aa + math.pi / 2, 'vr': rng.range(-10, 10)})
        api.shake(3 if fire > 0 else 2)
        api.sound('tick', {'i': N - i + (broken % 4), 'v': 0.8})
        if R['ring'].count == 0:
            api.sound('shatter', {'v': 0.7}); api.shake(8); fire = max(fire, 1.6)
            waves.append({'r': R['ring'].r * 0.5, 'a': 0.8})

    def step(h):
        nonlocal t, hp, target_flash, fire, done_t
        t += h
        target_flash = max(0, target_flash - h * 4)
        if fire > 0:
            fire = max(0, fire - h)
        for w in waves:
            w['r'] += h * 900; w['a'] -= h * 1.2
        while waves and waves[0]['a'] <= 0:
            waves.pop(0)
        spd = p['speed'] * (1.35 if fire > 0 else 1)
        sub = max(1, math.ceil((spd * h) / max(3, (p['thick'] / 2 + comet['r']) * 0.5)))
        hh = h / sub
        for s in range(sub):
            comet['x'] += comet['vx'] * hh; comet['y'] += comet['vy'] * hh
            if hp > 0:
                imp = collide_circle_point(comet, cx, cy, tr, 0, 0, 1)
                if imp > 0:
                    hp -= 1; target_flash = 1
                    api.sound('thud', {'v': 1}); api.shake(7)
                    fx.burst(rng, comet['x'], comet['y'], 18, {'speed': 300, 'life': 0.6, 'size': 6,
                                                               'color': p['cometColor'], 'kind': 2})
                    if hp == 0:
                        fire = p['fireTime']
                        waves.append({'r': tr, 'a': 1})
                        api.sound('boom'); api.shake(18)
                        fx.burst(rng, cx, cy, 120, {'speed': 650, 'life': 1.4, 'size': 7,
                                                    'color': lambda i: '#ffb347' if i % 3 else '#fff3b0',
                                                    'kind': 2, 'drag': 1.5})
            for i, R in enumerate(rings):
                R['ring'].collide(comet, cx, cy, t, 1, fire <= 0, lambda j, _imp, R=R, i=i: break_seg(R, j, i))
            if contain_in_circle(comet, cx, cy, wall, 1) > 0:
                api.sound('bounce', {'v': 0.5})
        # долго ничего не ломается — комета мягко «наводится» на ближайший живой сегмент
        if t - last_break > 1.5 and broken < total and (hp == 0 or not p['target']):
            best = None; bd = math.inf
            for R in rings:
                for j in range(R['ring'].n):
                    if not R['ring'].alive[j]:
                        continue
                    mx, my, _ = R['ring'].mid_point(j, t, cx, cy)
                    d = math.hypot(mx - comet['x'], my - comet['y'])
                    if d < bd:
                        bd = d; best = (mx, my)
            if best:
                k = min(1, (t - last_break - 1.5) * 0.6) * 30 * h
                comet['vx'] += ((best[0] - comet['x']) / bd) * spd * k
                comet['vy'] += ((best[1] - comet['y']) / bd) * spd * k
        set_speed(comet, spd)
        trail.extend([comet['x'], comet['y']])
        while len(trail) > p['trail'] * 2:
            del trail[:2]
        if fire > 0:
            fx.add(comet['x'], comet['y'], rng.range(-90, 90), rng.range(-90, 90),
                   {'life': 0.5, 'size': comet['r'] * 0.9, 'color': '#ff7a1a' if rng() < 0.5 else '#ffd23f',
                    'kind': 2, 'drag': 2})
        if done_t < 0 and broken >= total:
            done_t = t
        sim.finished = done_t >= 0 and t - done_t > 1.6

    def render(g):
        g.circle(cx, cy, wall, stroke='rgba(255,255,255,0.12)', width=2)
        for R in rings:
            R['ring'].draw(g, cx, cy, t, R['color'])
        if hp > 0:
            k = hp / p['targetHP']
            g.circle(cx, cy, tr * (1 + target_flash * 0.12),
                     fill='#fff' if target_flash > 0 else mix('#3a0a1a', p['cometColor'], 0.35 + 0.65 * k))
            g.circle(cx, cy, tr * 0.62, stroke='#fff', width=4)
            g.text(cx, cy + 2, str(hp), js_round(tr * 0.8), '#fff', weight=900, anchor='mm')
        for w in waves:
            g.set_alpha(max(0, w['a']))
            round_arc(g, cx, cy, w['r'], 0, TAU, '#ffb347', 14 * w['a'])
            g.set_alpha(1)
        # хвост кометы — сложением ('lighter'), как в canvas
        n = len(trail) // 2
        g.lighter(True)
        for k in range(1, n):
            f = k / n
            g.set_alpha(f * 0.9)
            g.line(trail[(k - 1) * 2], trail[(k - 1) * 2 + 1], trail[k * 2], trail[k * 2 + 1],
                   mix('#ff2a00', '#ffe066', f) if fire > 0 else p['cometColor'],
                   comet['r'] * 2 * f * (1.4 if fire > 0 else 1), cap='round')
        g.lighter(False)
        g.set_alpha(1)
        g.circle(comet['x'], comet['y'], comet['r'] * (1.25 if fire > 0 else 1), fill='#fff')
        if done_t >= 0:
            banner(g, cx, cy, 'ВСЁ!', '#ffd23f')

    def stats():
        return [['Сегментов', total - broken]] + ([['Мишень', hp if hp > 0 else '💥']] if p['target'] else [])

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


COMET = {
    'id': 'comet',
    'title': 'Комета в кольцах',
    'desc': 'Комета пробивает кольца; мишень в центре бьётся за 3 удара, ядро зажигает комету.',
    'params': [
        {'key': 'rings', 'label': 'Колец', 'type': 'range', 'min': 1, 'max': 14, 'step': 1, 'def': 6, 'rand': [4, 9]},
        {'key': 'segs', 'label': 'Сегментов в кольце', 'type': 'range', 'min': 6, 'max': 72, 'step': 1, 'def': 24, 'rand': [12, 40]},
        {'key': 'R', 'label': 'Внешний радиус', 'type': 'range', 'min': 250, 'max': 520, 'step': 1, 'def': 450, 'rand': [380, 500]},
        {'key': 'innerR', 'label': 'Внутренний радиус', 'type': 'range', 'min': 60, 'max': 260, 'step': 1, 'def': 140, 'rand': [100, 190]},
        {'key': 'thick', 'label': 'Толщина колец', 'type': 'range', 'min': 3, 'max': 30, 'step': 1, 'def': 12, 'rand': [6, 20]},
        {'key': 'speed', 'label': 'Скорость кометы', 'type': 'range', 'min': 300, 'max': 2200, 'step': 10, 'def': 950, 'rand': [700, 1400]},
        {'key': 'cometR', 'label': 'Размер кометы', 'type': 'range', 'min': 5, 'max': 30, 'step': 1, 'def': 11, 'rand': [8, 16]},
        {'key': 'trail', 'label': 'Длина хвоста', 'type': 'range', 'min': 5, 'max': 140, 'step': 1, 'def': 60},
        {'key': 'spin', 'label': 'Вращение колец', 'type': 'range', 'min': 0, 'max': 120, 'step': 1, 'def': 18, 'unit': '°/с'},
        {'key': 'target', 'label': 'Шарик-мишень в центре', 'type': 'toggle', 'def': True},
        {'key': 'targetHP', 'label': 'Ударов по мишени', 'type': 'range', 'min': 1, 'max': 12, 'step': 1, 'def': 3, 'rand': [2, 5]},
        {'key': 'fireTime', 'label': 'Горение кометы', 'type': 'range', 'min': 1, 'max': 20, 'step': 0.5, 'def': 5, 'unit': 'с'},
        {'key': 'colorIn', 'label': 'Цвет колец внутри', 'type': 'color', 'def': '#ffffff'},
        {'key': 'colorOut', 'label': 'Цвет колец снаружи', 'type': 'color', 'def': '#b9a3ff'},
        {'key': 'cometColor', 'label': 'Цвет кометы', 'type': 'color', 'def': '#ff4d8d'},
    ],
    'create': comet_create,
}
