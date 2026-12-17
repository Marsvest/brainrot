# Общее ядро для «Побег из колец» и «Шарик в кольцах»: шарик с гравитацией внутри вращающихся колец с проходами.
# Порция src/presets/ringCore.js.
import math
from types import SimpleNamespace
from PIL import Image
from engine.stage import Sim
from engine.canvas import G
from engine.physics import TAU, DEG, collide_arc, clamp_speed
from engine.color import mix, hsl_to_hex


def create_ring_sim(p, api, mode):
    rng, cx, cy, fx = api.rng, api.cx, api.cy, api.fx
    character = mode == 'character'
    half = p['thick'] / 2
    inner_r0 = min(p['innerR'], p['outerR'] - 10)
    # шарик должен помещаться между кольцами: иначе уменьшаем шарик (классика) или число колец
    N = max(1, round(p['rings']))
    br = p['ballR']
    spacing_of = lambda n: (p['outerR'] - inner_r0) / (n - 1) if n > 1 else math.inf
    need = lambda r: 2 * r + p['thick'] + 6
    if not character and spacing_of(N) < need(br):
        br = max(4, (spacing_of(N) - p['thick'] - 6) / 2)
    while N > 1 and spacing_of(N) < need(br):
        N -= 1
    ball = {'x': cx, 'y': cy, 'vx': 0.0, 'vy': 0.0, 'r': br}
    a0 = rng() * TAU; s0 = rng.range(380, 650)
    ball['vx'] = math.cos(a0) * s0; ball['vy'] = math.sin(a0) * s0
    inner_r = inner_r0
    rings = []
    for i in range(N):
        t = 0 if N == 1 else i / (N - 1)
        R = inner_r + (p['outerR'] - inner_r) * t
        R = max(R, ball['r'] + half + 6)
        direction = (1 if i % 2 == 0 else -1) if p['alt'] else 1
        omega = direction * p['spin'] * DEG * (1 + i * 0.06 if character else 1)
        min_gap = (ball['r'] * 2.6 + p['thick']) / R
        color = (hsl_to_hex((p['hue'] + t * p['hueRange']) % 360, 95, 60) if character
                 else mix(p['colorIn'], p['colorOut'], t))
        rings.append({'R': R, 'g0': -math.pi / 2 + i * p['shift'] * DEG, 'omega': omega,
                      'gap': max(p['gap'] * DEG, min_gap), 'color': color, 'flash': 0})
    trail = []
    t = 0; cur = 0; bounces = 0; ring_time = 0; done_t = -1; squash = 0; blink = 0
    max_speed = 2600; min_speed = 320 if character else 260
    sim = Sim()

    def shatter(i):
        nonlocal t
        r = rings[i]
        gc = r['g0'] + r['omega'] * t
        n = min(320, math.floor((r['R'] * TAU) / (10 if character else 6)))
        for k in range(n):
            a = gc + r['gap'] / 2 + (k / n) * (TAU - r['gap'])
            x = cx + math.cos(a) * r['R']; y = cy + math.sin(a) * r['R']
            sp = rng.range(60, 520)
            tx = -math.sin(a) * r['omega'] * r['R']; ty = math.cos(a) * r['omega'] * r['R']
            fx.add(x, y, math.cos(a) * sp + tx + rng.range(-60, 60), math.sin(a) * sp + ty + rng.range(-60, 60), {
                'life': rng.range(0.7, 1.8), 'size': rng.range(3, 3 + p['thick'] * 0.7),
                'color': hsl_to_hex(rng() * 360, 95, 62) if character else r['color'],
                'g': p['gravity'] * 0.5 + 200, 'drag': 0.6, 'kind': 2 if character else 1,
                'rot': a + math.pi / 2, 'vr': rng.range(-12, 12)})
        api.shake(6 if character else 9 + p['thick'] * 0.3)
        api.sound('note' if character else 'shatter', {'i': i + 5, 'v': 0.9})
        if character:
            api.sound('pop', {'v': 1})

    def draw_ball(g):
        sp = math.hypot(ball['vx'], ball['vy']) or 1
        ang = math.atan2(ball['vy'], ball['vx'])
        if character and squash > 0:
            # сжатие вдоль направления движения: оффскрин-эллипс, повёрнутый как canvas rotate(ang)
            rx = ball['r'] * (1 + squash * 0.25); ry = ball['r'] * (1 - squash * 0.2)
            pad = 6
            off = G(round(rx) * 2 + pad * 2, round(ry) * 2 + pad * 2, 1, mode='RGBA')
            off.ellipse(pad + rx, pad + ry, rx, ry, fill=p['ballColor'])
            rot = off.im.rotate(math.degrees(-ang), resample=Image.BILINEAR, expand=True)
            holder = SimpleNamespace(im=rot, ss=1, w=rot.width, h=rot.height)
            g.paste(holder, ball['x'] - rot.width / 2, ball['y'] - rot.height / 2)
        else:
            g.circle(ball['x'], ball['y'], ball['r'], fill=p['ballColor'])
        if character and ball['r'] >= 6:
            # глазки смотрят по направлению движения
            lx = (ball['vx'] / sp) * ball['r'] * 0.22; ly = (ball['vy'] / sp) * ball['r'] * 0.22
            er = ball['r'] * 0.26
            for sx in (-1, 1):
                ex = ball['x'] + sx * ball['r'] * 0.36 + lx; ey = ball['y'] - ball['r'] * 0.15 + ly
                g.ellipse(ex, ey, er, er * 0.15 if blink > 0 else er * 1.15, fill='#fff')
                if blink <= 0:
                    g.circle(ex + lx * 0.5, ey + ly * 0.5, er * 0.55, fill='#111')
            g.arc(ball['x'] + lx, ball['y'] + ball['r'] * 0.25 + ly, ball['r'] * 0.28, 0.2,
                  math.pi - 0.2, '#111', max(1.5, ball['r'] * 0.09))

    def step(h):
        nonlocal t, cur, bounces, ring_time, done_t, squash, blink
        t += h; ring_time += h
        for r in rings:
            r['flash'] = max(0, r['flash'] - h * 3)
        squash = max(0, squash - h * 5)
        blink -= h
        sp = math.hypot(ball['vx'], ball['vy'])
        sub = max(1, math.ceil((sp * h) / max(2, (ball['r'] + half) * 0.5)))
        hh = h / sub
        for s in range(sub):
            ball['vy'] += p['gravity'] * hh
            ball['x'] += ball['vx'] * hh; ball['y'] += ball['vy'] * hh
            if cur < N:
                r = rings[cur]
                # если шарик долго не может выбраться — проход потихоньку расширяется
                extra = min(1.2, (ring_time - 9) * 0.08) if ring_time > 9 else 0
                gap = min(TAU * 0.6, r['gap'] + extra)
                gc = r['g0'] + r['omega'] * t
                imp = collide_arc(ball, cx, cy, r['R'], half, gc + gap / 2, TAU - gap, r['omega'], p['bounce'])
                if imp > 30:
                    r['flash'] = 1; bounces += 1
                    if character:
                        squash = 1
                        k = 1 + p['boost'] / 100
                        ball['vx'] *= k; ball['vy'] *= k
                        api.sound('note', {'i': bounces, 'v': min(1, imp / 1200)})
                        fx.burst(rng, ball['x'], ball['y'], 6, {'speed': 160, 'life': 0.4, 'size': 5,
                                                                'color': r['color'], 'kind': 2})
                    else:
                        api.sound('bounce', {'i': cur, 'v': min(1, imp / 1400)})
                        fx.burst(rng, ball['x'], ball['y'], 4, {'speed': 120, 'life': 0.35, 'size': 4,
                                                                'color': r['color']})
                    clamp_speed(ball, min_speed, max_speed)
                d = math.hypot(ball['x'] - cx, ball['y'] - cy)
                if d > r['R'] + half + ball['r'] + 1:
                    shatter(cur); cur += 1; ring_time = 0
                    if cur >= N:
                        done_t = t
        if p['trail']:
            trail.extend([ball['x'], ball['y']])
            max_len = round(p['trailLen']) * 2
            if len(trail) > max_len:
                del trail[:len(trail) - max_len]
        if character and blink < -3:
            blink = 0.15
        sim.finished = done_t >= 0 and t - done_t > 1.4

    def render(g):
        for i in range(N - 1, cur - 1, -1):
            r = rings[i]
            extra = min(1.2, (ring_time - 9) * 0.08) if (i == cur and ring_time > 9) else 0
            gap = min(TAU * 0.6, r['gap'] + extra)
            gc = r['g0'] + r['omega'] * t
            a0 = gc + gap / 2; a1 = gc + gap / 2 + TAU - gap
            g.set_alpha(1 if i == cur else (0.85 if character else 0.92))
            g.arc(cx, cy, r['R'], a0, a1, r['color'], p['thick'])
            # круглые концы линии (canvas lineCap='round')
            for a in (a0, a1):
                g.circle(cx + math.cos(a) * r['R'], cy + math.sin(a) * r['R'], half, fill=r['color'])
            if r['flash'] > 0:
                g.set_alpha(r['flash'] * 0.9)
                g.arc(cx, cy, r['R'], a0, a1, '#fff', p['thick'] * (1 + r['flash'] * 0.6))
        g.set_alpha(1)
        # хвост (в canvas — 'lighter'; здесь альфа, свечение добавляет bloom сцены)
        if p['trail'] and len(trail) > 4:
            n = len(trail) // 2
            tc = hsl_to_hex((p['hue'] + t * 90) % 360, 95, 62) if character else p['ballColor']
            for k in range(1, n):
                f = k / n
                g.set_alpha(f * 0.8)
                g.line(trail[(k - 1) * 2], trail[(k - 1) * 2 + 1], trail[k * 2], trail[k * 2 + 1],
                       tc, max(1, ball['r'] * 2 * f), cap='round')
            g.set_alpha(1)
        draw_ball(g)

    def stats():
        return [['Колец', N - cur], ['Ударов', bounces]]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim
