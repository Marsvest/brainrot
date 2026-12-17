# Множители x1-x4: порция src/presets/multipliers.js.
import math
from engine.stage import Sim
from engine.physics import TAU, DEG, collide_arc, collide_all, clamp_speed, mod
from engine.color import hsl_to_hex
from presets.common import banner, js_round, round_arc

BADGE = ['#5ee6a8', '#e07bd0', '#3ee26b', '#ffb84d', '#58c7ff', '#ff6b6b']


def multi_create(p, api):
    cx, cy, rng, fx = api.cx, api.cy, api.rng, api.fx
    L = js_round(p['levels']); R = p['R']; thick = 6; half = thick / 2
    r_in = max(R * 0.2, p['tube'] * 1.3)
    spacing = min(p['tube'] + thick, (R * 0.86 - r_in) / max(1, L - 1))
    bowls = []
    for i in range(L):
        r = r_in + i * spacing
        bowls.append({'r': r, 'm': L - i, 'gw': max((p['ballR'] * 2.8 + thick) / r, (p['tube'] * 0.8) / r),
                      'phase': i * p['spiral'] * DEG, 'flash': 0})
    out_gap = max(p['outGap'] * DEG, (p['ballR'] * 3 + thick) / R)
    arc_half = (p['arc'] * DEG) / 2
    balls = []; falling = []
    t = 0; spawn_t = 0; created = 0; lost = 0; max_hit = False

    def add(x, y, vx, vy, mask, hue):
        nonlocal created
        balls.append({'x': x, 'y': y, 'vx': vx, 'vy': vy, 'r': p['ballR'], 'mask': mask, 'hue': hue,
                      'd': math.hypot(x - cx, y - cy)})
        created += 1

    def spawn():
        add(cx + rng.range(-r_in * 0.3, r_in * 0.3), cy - r_in * 0.4, rng.range(-60, 60), 0, 0, rng() * 360)

    for i in range(p['count']):
        spawn()

    def center_ang(bw):
        return math.pi / 2 + math.sin(t * p['swingSpeed'] * TAU * 0.5 + bw['phase']) * p['swing'] * DEG

    def omega_of(bw):
        return math.cos(t * p['swingSpeed'] * TAU * 0.5 + bw['phase']) * p['swing'] * DEG * p['swingSpeed'] * TAU * 0.5
    sim = Sim()  # finished всегда False

    def step(h):
        nonlocal t, spawn_t, lost, max_hit
        t += h
        spawn_t += h
        if spawn_t >= p['spawn']:
            spawn_t = 0
            if len(balls) < p['limit']:
                spawn()
        for bw in bowls:
            bw['flash'] = max(0, bw['flash'] - h * 3)
        sub = 2; hh = h / sub
        o_rot = t * p['spin'] * DEG
        for s in range(sub):
            # в JS условие i < balls.length пересматривается каждый виток — клоны тоже шагают
            i = 0
            while i < len(balls):
                b = balls[i]
                b['vy'] += p['gravity'] * hh
                b['x'] += b['vx'] * hh; b['y'] += b['vy'] * hh
                d = math.hypot(b['x'] - cx, b['y'] - cy)
                for k in range(L):
                    bw = bowls[k]; ca = center_ang(bw); om = omega_of(bw)
                    if abs(d - bw['r']) < b['r'] + half + 4:
                        collide_arc(b, cx, cy, bw['r'], half, ca + bw['gw'] / 2, arc_half - bw['gw'] / 2, om, 0.6)
                        collide_arc(b, cx, cy, bw['r'], half, ca - arc_half, arc_half - bw['gw'] / 2, om, 0.6)
                    # ворота-множитель
                    if b['d'] < bw['r'] and d >= bw['r'] and not (b['mask'] & (1 << k)):
                        a = math.atan2(b['y'] - cy, b['x'] - cx)
                        if abs(mod(a - ca + math.pi, TAU) - math.pi) < bw['gw'] / 2 + 0.05:
                            b['mask'] |= 1 << k
                            bw['flash'] = 1
                            api.sound('clone', {'i': bw['m'] * 2 + (created % 5)})
                            for j in range(1, bw['m']):
                                if len(balls) >= p['limit']:
                                    max_hit = True
                                    break
                                add(b['x'] + rng.range(-3, 3), b['y'] + rng.range(-3, 3),
                                    b['vx'] + rng.range(-160, 160), b['vy'] + rng.range(-40, 80),
                                    b['mask'], (b['hue'] + j * 30) % 360)
                            if len(balls) < 300:
                                fx.burst(rng, b['x'], b['y'], 6, {'speed': 160, 'life': 0.4, 'size': 4,
                                                                  'color': BADGE[(bw['m'] - 1) % len(BADGE)], 'kind': 2})
                b['d'] = math.hypot(b['x'] - cx, b['y'] - cy)
                # внешнее кольцо со щелью
                if b['d'] > R - 40:
                    collide_arc(b, cx, cy, R, half, o_rot + out_gap / 2, TAU - out_gap, p['spin'] * DEG, 0.7)
                clamp_speed(b, 0, 2000)
                i += 1
            collide_all(balls, p['ballR'], 0.5)
        for i in range(len(balls) - 1, -1, -1):
            b = balls[i]
            if math.hypot(b['x'] - cx, b['y'] - cy) > R + half + b['r'] + 2:
                balls.pop(i); falling.append(b); lost += 1
        for i in range(len(falling) - 1, -1, -1):
            b = falling[i]
            b['vy'] += p['gravity'] * h; b['x'] += b['vx'] * h; b['y'] += b['vy'] * h
            if b['y'] > 2100 or b['x'] < -100 or b['x'] > 1180:
                falling.pop(i)
        if len(balls) < p['limit'] * 0.8:
            max_hit = False

    def render(g):
        # труба
        pw = p['ballR'] * 1.8
        g.set_alpha(0.7)
        g.line(cx - pw, cy - R - 120, cx - pw, cy - r_in * 0.4, p['ringColor'], 5, cap='round')
        g.line(cx + pw, cy - R - 120, cx + pw, cy - r_in * 0.4, p['ringColor'], 5, cap='round')
        g.set_alpha(1)
        o_rot = t * p['spin'] * DEG
        round_arc(g, cx, cy, R, o_rot + out_gap / 2, o_rot + TAU - out_gap / 2, p['ringColor'], thick)
        # треугольник-маркер щели
        ma = o_rot
        g.polygon([(cx + math.cos(ma) * (R - 10), cy + math.sin(ma) * (R - 10)),
                   (cx + math.cos(ma - 0.05) * (R - 40), cy + math.sin(ma - 0.05) * (R - 40)),
                   (cx + math.cos(ma + 0.05) * (R - 40), cy + math.sin(ma + 0.05) * (R - 40))], fill='#fff')
        for bw in bowls:
            ca = center_ang(bw)
            col = '#fff' if bw['flash'] > 0 else p['ringColor']
            round_arc(g, cx, cy, bw['r'], ca + bw['gw'] / 2, ca + arc_half, col, thick)
            round_arc(g, cx, cy, bw['r'], ca - arc_half, ca - bw['gw'] / 2, col, thick)
        all_balls = balls + falling
        for b in all_balls:
            c = hsl_to_hex(js_round(b['hue'] / 15) * 15, 95, 62) if p['rainbow'] else '#fff'
            g.circle(b['x'], b['y'], b['r'], fill=c)
        # бейджи xN
        for bw in bowls:
            ca = center_ang(bw)
            x = cx + math.cos(ca) * bw['r']; y = cy + math.sin(ca) * bw['r']
            rr = max(14, min(26, p['tube'] * 0.42)) * (1 + bw['flash'] * 0.35)
            g.set_alpha(0.92)
            g.circle(x, y, rr, fill=BADGE[(bw['m'] - 1) % len(BADGE)])
            g.set_alpha(1)
            g.text(x, y + 1, 'x' + str(bw['m']), js_round(rr * 0.95), '#111', weight=800, anchor='mm')
        if max_hit:
            banner(g, cx, cy - R - 60, 'ЛИМИТ!', '#ffd166')

    def stats():
        return [['Шариков', len(balls)], ['Создано', created], ['Улетело', lost]]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


MULTI = {
    'id': 'multi',
    'title': 'Множители x1-x4',
    'desc': 'Шарики сыплются по трубе в качающиеся желоба: проход через ворота xN даёт N шариков. Лишние улетают в щель.',
    'params': [
        {'key': 'R', 'label': 'Радиус', 'type': 'range', 'min': 250, 'max': 520, 'step': 1, 'def': 430, 'rand': [360, 490]},
        {'key': 'tube', 'label': 'Ширина трубы', 'type': 'range', 'min': 24, 'max': 120, 'step': 1, 'def': 46, 'rand': [34, 70]},
        {'key': 'count', 'label': 'Шариков в начале', 'type': 'range', 'min': 1, 'max': 20, 'step': 1, 'def': 2, 'rand': [1, 6]},
        {'key': 'levels', 'label': 'Уровней (x1…xN)', 'type': 'range', 'min': 2, 'max': 6, 'step': 1, 'def': 4, 'rand': [3, 5]},
        {'key': 'spawn', 'label': 'Новый шарик каждые', 'type': 'range', 'min': 0.2, 'max': 5, 'step': 0.1, 'def': 1.2, 'unit': 'с'},
        {'key': 'swing', 'label': 'Качание желобов', 'type': 'range', 'min': 0, 'max': 80, 'step': 1, 'def': 28, 'unit': '°', 'rand': [10, 50]},
        {'key': 'swingSpeed', 'label': 'Скорость качания', 'type': 'range', 'min': 0, 'max': 3, 'step': 0.05, 'def': 0.9, 'rand': [0.4, 1.6]},
        {'key': 'spiral', 'label': 'Спираль (сдвиг фаз)', 'type': 'range', 'min': 0, 'max': 180, 'step': 1, 'def': 50, 'unit': '°'},
        {'key': 'arc', 'label': 'Длина желобов', 'type': 'range', 'min': 40, 'max': 170, 'step': 1, 'def': 110, 'unit': '°', 'rand': [80, 150]},
        {'key': 'outGap', 'label': 'Щель внешнего кольца', 'type': 'range', 'min': 5, 'max': 90, 'step': 1, 'def': 18, 'unit': '°', 'rand': [10, 35]},
        {'key': 'spin', 'label': 'Вращение кольца', 'type': 'range', 'min': 0, 'max': 180, 'step': 1, 'def': 35, 'unit': '°/с'},
        {'key': 'gravity', 'label': 'Гравитация', 'type': 'range', 'min': 200, 'max': 2500, 'step': 10, 'def': 1000, 'rand': [600, 1600]},
        {'key': 'ballR', 'label': 'Размер шариков', 'type': 'range', 'min': 4, 'max': 16, 'step': 1, 'def': 8, 'rand': [6, 11]},
        {'key': 'limit', 'label': 'Лимит шариков', 'type': 'range', 'min': 50, 'max': 1000, 'step': 10, 'def': 450, 'rand': [250, 600]},
        {'key': 'ringColor', 'label': 'Цвет колец', 'type': 'color', 'def': '#ff5a4a'},
        {'key': 'rainbow', 'label': 'Радужные шарики', 'type': 'toggle', 'def': True},
    ],
    'create': multi_create,
}
