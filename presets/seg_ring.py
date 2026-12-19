# Кольцо из сегментов-«кирпичиков», которые можно разбивать по одному.
# Порция src/presets/segRing.js.
import math
from engine.physics import TAU, mod, collide_arc
from presets.common import round_arc


class SegRing:
    def __init__(self, r, thick, n, omega, phase, hp=1, gap_px=6):
        self.r = r; self.thick = thick; self.half = thick / 2
        self.n = n; self.omega = omega; self.phase = phase
        self.w = TAU / n
        # визуальный/физический зазор между сегментами + скругление концов
        self.pad = min(self.w * 0.3, (gap_px / 2 + self.half) / r)
        self.alive = [1] * n
        self.hp = [float(hp)] * n
        self.max_hp = hp
        self.count = n
        self.flash = [0.0] * n

    def rot(self, t):
        return self.phase + self.omega * t

    def start(self, j, t):
        return self.rot(t) + j * self.w + self.pad

    @property
    def span(self):
        return max(0.001, self.w - 2 * self.pad)

    def index(self, angle, t):
        return int(mod(angle - self.rot(t), TAU) / self.w) % self.n

    def kill(self, j):
        if self.alive[j]:
            self.alive[j] = 0
            self.count -= 1

    def collide(self, b, cx, cy, t, e, solid, on_hit):
        """Столкновение шарика; on_hit(j, impact) вызывается при касании живого сегмента."""
        if not self.count:
            return False
        d = math.hypot(b['x'] - cx, b['y'] - cy)
        if abs(d - self.r) > self.half + b['r'] + 2:
            return False
        j = self.index(math.atan2(b['y'] - cy, b['x'] - cx), t)
        for k in (j, j - 1, j + 1):
            jj = int(mod(k, self.n))
            if not self.alive[jj]:
                continue
            imp = collide_arc(b, cx, cy, self.r, self.half, self.start(jj, t), self.span, self.omega, e, solid)
            if imp >= 0:
                on_hit(jj, imp)
                return True
        return False

    def step(self, h):
        for j in range(self.n):
            if self.flash[j] > 0:
                self.flash[j] = max(0, self.flash[j] - h * 4)

    def draw(self, g, cx, cy, t, color, show_hp=False):
        if not self.count:
            return
        for j in range(self.n):
            if not self.alive[j] or (show_hp and self.hp[j] < self.max_hp):
                continue
            a = self.start(j, t)
            round_arc(g, cx, cy, self.r, a, a + self.span, color, self.thick)
        if show_hp:
            for j in range(self.n):
                if not self.alive[j] or self.hp[j] >= self.max_hp:
                    continue
                a = self.start(j, t)
                g.set_alpha(0.25 + 0.75 * (self.hp[j] / self.max_hp))
                round_arc(g, cx, cy, self.r, a, a + self.span, color, self.thick)
            g.set_alpha(1)
        for j in range(self.n):
            if not self.alive[j] or self.flash[j] <= 0:
                continue
            a = self.start(j, t)
            g.set_alpha(self.flash[j])
            round_arc(g, cx, cy, self.r, a, a + self.span, '#fff', self.thick)
        g.set_alpha(1)

    def mid_point(self, j, t, cx, cy):
        a = self.start(j, t) + self.span / 2
        return [cx + math.cos(a) * self.r, cy + math.sin(a) * self.r, a]
