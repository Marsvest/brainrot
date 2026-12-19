# Частицы: искры, осколки, конфетти. Рисуются в режиме сложения цветов — отсюда «свечение».
# Порция src/engine/fx.js.
import math

class Particles:
    def __init__(self, mx=4000):
        self.max = mx
        self.p = []

    def clear(self):
        self.p.clear()

    def add(self, x, y, vx, vy, o=None):
        o = o or {}
        if len(self.p) >= self.max:
            return
        life = o.get('life', 1)
        self.p.append({
            'x': x, 'y': y, 'vx': vx, 'vy': vy, 'life': life, 'max': life,
            'size': o.get('size', 4), 'color': o.get('color', '#fff'),
            'g': o.get('g', 0), 'drag': o.get('drag', 0), 'kind': o.get('kind', 0),
            'rot': o.get('rot', 0), 'vr': o.get('vr', 0),
        })

    def burst(self, rng, x, y, n, o=None):
        """Радиальный взрыв частиц."""
        o = o or {}
        for i in range(n):
            a = rng() * 6.283185307179586
            s = (o.get('speed', 300)) * (0.3 + rng() * 0.9)
            color = o['color'](i) if callable(o.get('color')) else o.get('color', '#fff')
            self.add(x, y, math.cos(a) * s + o.get('vx', 0), math.sin(a) * s + o.get('vy', 0), {
                **o, 'life': (o.get('life', 0.8)) * (0.5 + rng() * 0.8),
                'rot': rng() * 6.28, 'vr': (rng() - 0.5) * 20, 'color': color,
            })

    def step(self, h):
        p = self.p
        out = []
        for q in p:
            q['life'] -= h
            if q['life'] <= 0:
                continue
            q['vy'] += q['g'] * h
            if q['drag']:
                k = max(0, 1 - q['drag'] * h)
                q['vx'] *= k; q['vy'] *= k
            q['x'] += q['vx'] * h; q['y'] += q['vy'] * h; q['rot'] += q['vr'] * h
            out.append(q)
        self.p = out

    def render(self, g):
        if not self.p:
            return
        g.set_alpha(1)
        for q in self.p:
            a = q['life'] / q['max']
            g.set_alpha(a if a < 1 else 1)
            if q['kind'] == 1:
                L = q['size'] * 1.6
                c = math.cos(q['rot']) * L; s = math.sin(q['rot']) * L
                g.line(q['x'] - c, q['y'] - s, q['x'] + c, q['y'] + s, q['color'],
                       max(1.5, q['size'] * 0.55), cap='round')
            elif q['kind'] == 2:
                g.circle(q['x'], q['y'], q['size'] * (0.4 + 0.6 * a), fill=q['color'])
            else:
                s = q['size'] * (0.5 + 0.5 * a)
                g.rect(q['x'] - s / 2, q['y'] - s / 2, s, s, fill=q['color'])
