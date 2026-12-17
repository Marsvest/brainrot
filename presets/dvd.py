# DVD-логотип: порция src/presets/dvd.js.
import math
from engine.stage import Sim
from engine.color import hsl_to_hex
from presets.common import banner, js_round

def dvd_create(p, api):
    cx, cy, rng, fx = api.cx, api.cy, api.rng, api.fx
    lw = 230 * p['scale']; lh = 110 * p['scale']
    # подбираем поле так, чтобы первый логотип гарантированно попал в угол
    fw = (1080 - lw) if p['area'] == 'full' else (960 - lw)
    fh = (1920 - lh) if p['area'] == 'full' else (1000 - lh)
    k = int(p['corner'])
    if k:
        # за k отскоков: (a-1) отскоков по X и (b-1) по Y, a+b-2 = k
        a = math.ceil((k + 2) / 2); b = k + 2 - a
        if a == b:
            a += 1; b -= 1
        unit = min(fw / a, fh / b)
        fw = unit * a; fh = unit * b
    x0 = cx - (fw + lw) / 2; y0 = cy - (fh + lh) / 2
    logos = []
    for i in range(p['logos']):
        guaranteed = i == 0 and k
        s = p['speed']
        logos.append({
            'x': 0 if guaranteed else rng() * fw, 'y': 0 if guaranteed else rng() * fh,
            'vx': s * (1 if guaranteed else rng.sign()), 'vy': s * (1 if guaranteed else rng.sign()),
            'hue': rng() * 360, 'trail': [], 'flash': 0,
        })
    t = 0; corners = 0; wall_hits = 0; corner_banner = 0

    def step(h):
        nonlocal t, corners, wall_hits, corner_banner
        t += h
        corner_banner = max(0, corner_banner - h)
        for L in logos:
            L['flash'] = max(0, L['flash'] - h * 2)
            L['x'] += L['vx'] * h; L['y'] += L['vy'] * h
            hx = hy = False
            if L['x'] < 0:
                L['x'] = -L['x']; L['vx'] = abs(L['vx']); hx = True
            if L['x'] > fw:
                L['x'] = 2 * fw - L['x']; L['vx'] = -abs(L['vx']); hx = True
            if L['y'] < 0:
                L['y'] = -L['y']; L['vy'] = abs(L['vy']); hy = True
            if L['y'] > fh:
                L['y'] = 2 * fh - L['y']; L['vy'] = -abs(L['vy']); hy = True
            if hx or hy:
                L['hue'] = (L['hue'] + 60 + rng() * 120) % 360
                wall_hits += 1
                near_x = L['x'] < 6 or L['x'] > fw - 6
                near_y = L['y'] < 6 or L['y'] > fh - 6
                if near_x and near_y and t > 0.2:
                    corners += 1; L['flash'] = 1; corner_banner = 2.2
                    px = x0 + (0 if L['x'] < 6 else fw + lw)
                    py = y0 + (0 if L['y'] < 6 else fh + lh)
                    fx.burst(rng, px, py, 220, {'speed': 800, 'life': 1.8, 'size': 8,
                                                'color': lambda i: hsl_to_hex(i * 13, 95, 62),
                                                'kind': 2, 'g': 600, 'drag': 0.8})
                    api.sound('boom'); api.shake(18)
                    for n in range(5):
                        api.sound('note', {'i': n * 2})
                else:
                    api.sound('thud', {'v': 0.5})
            L['trail'].extend([L['x'], L['y'], L['hue']])
            if len(L['trail']) > 30:
                del L['trail'][:3]

    def render(g):
        if p['border']:
            g.stroke_rect(x0, y0, fw + lw, fh + lh, 'rgba(255,255,255,0.35)', 4)

        def draw(L, x, y, hue, alpha):
            g.set_alpha(alpha)
            c = hsl_to_hex(hue, 95, 60)
            g.text(x + lw / 2, y + lh * 0.38, p['text'] or 'DVD', js_round(lh * 0.62), c,
                   weight=900, italic=True, anchor='mm', max_w=lw * 0.98, family='Unbounded')
            g.ellipse(x + lw / 2, y + lh * 0.82, lw * 0.42, lh * 0.13, fill=c)
            g.text(x + lw / 2, y + lh * 0.83, 'VIDEO', js_round(lh * 0.16), '#000', weight=900, anchor='mm')

        for L in logos:
            tr = L['trail']
            if p['trail']:
                for kk in range(0, max(0, len(tr) - 3), 3):
                    draw(L, x0 + tr[kk], y0 + tr[kk + 1], tr[kk + 2], (kk / len(tr)) * 0.25)
            draw(L, x0 + L['x'], y0 + L['y'], L['hue'], 1)
            if L['flash'] > 0:
                g.set_alpha(L['flash'])
                g.stroke_rect(x0 + L['x'] - 6, y0 + L['y'] - 6, lw + 12, lh + 12, '#fff', 6)
        g.set_alpha(1)
        if corner_banner > 0:
            banner(g, cx, cy, 'В УГОЛ!!!', '#ffd60a')

    def stats():
        return [['Углов', corners], ['Отскоков', wall_hits]]

    return Sim(step=step, render=render, stats=stats)

DVD = {
    'id': 'dvd', 'cat': 'art', 'isNew': True,
    'title': 'DVD-логотип',
    'desc': 'Тот самый логотип DVD отскакивает от стенок и меняет цвет. Попадёт ли ровно в угол? (Спойлер: да.)',
    'params': [
        {'key': 'text', 'label': 'Текст логотипа', 'type': 'text', 'def': 'DVD'},
        {'key': 'logos', 'label': 'Логотипов', 'type': 'range', 'min': 1, 'max': 12, 'step': 1, 'def': 1, 'rand': [1, 5]},
        {'key': 'speed', 'label': 'Скорость', 'type': 'range', 'min': 100, 'max': 1500, 'step': 10, 'def': 420, 'rand': [300, 800]},
        {'key': 'scale', 'label': 'Размер логотипа', 'type': 'range', 'min': 0.4, 'max': 2, 'step': 0.05, 'def': 1, 'rand': [0.7, 1.3]},
        {'key': 'corner', 'label': 'Гарантированный угол', 'type': 'select', 'def': '3',
         'options': [['0', 'Нет (как повезёт)'], ['2', 'Через 2 отскока'], ['3', 'Через 3 отскока'], ['5', 'Через 5 отскоков'], ['7', 'Через 7 отскоков']]},
        {'key': 'area', 'label': 'Поле', 'type': 'select', 'def': 'box', 'options': [['box', 'Рамка'], ['full', 'Весь кадр']]},
        {'key': 'trail', 'label': 'Шлейф', 'type': 'toggle', 'def': True},
        {'key': 'border', 'label': 'Показывать рамку', 'type': 'toggle', 'def': True},
    ],
    'create': dvd_create,
}
