# Stage — «сцена»: крутит симуляцию с фиксированным шагом, рисует фон, частицы, свечение и оверлеи.
# Порция src/engine/stage.js.
import math
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
from .fx import Particles
from .rng import make_rng
from .canvas import G, parse_color

W, H = 1080, 1920
# Области кадра в мировых координатах (мир всегда 1080×1920). guide — зона «под вебку».
AREAS = {
    'full': {'label': 'Весь кадр 9:16', 'x': 0, 'y': 0, 'w': 1080, 'h': 1920, 'guide': {'x': 0, 'y': 400, 'w': 1080, 'h': 1120}},
    'square': {'label': 'Квадрат 1:1', 'x': 0, 'y': 420, 'w': 1080, 'h': 1080},
    'half': {'label': 'Нижняя половина (1080×960)', 'x': 0, 'y': 480, 'w': 1080, 'h': 960},
}

def guide_of(area):
    return AREAS[area].get('guide') or AREAS[area]

STEP = 1 / 120

class Sim:
    """Объект, который возвращает preset.create(): step/render/stats + флаг finished."""
    def __init__(self, step=None, render=None, stats=None):
        self.step = step
        self.render = render
        self.stats = stats
        self.finished = False

class Stage:
    def __init__(self, audio=None, ss=2):
        self.audio = audio
        self.ss = ss
        self.thumb = False
        self.fx = Particles(5000)
        self.speed = 1
        self.acc = 0
        self.settings = {'glow': 0.55, 'bg': 'black', 'counters': False, 'title': '', 'autoRestart': True, 'area': 'full'}
        self.stars = []
        for i in range(160):
            r = make_rng(i * 7919 + 13)
            self.stars.append([r() * W, r() * H, r() * 2.2 + 0.6, r() * 6.28])
        # тряска в браузере на Math.random — отдельный детерминированный rng
        self._jitter = make_rng(0x1234ABCD)
        self._bg_cache = {}
        self.sim = None

    def load(self, preset, params, seed):
        self.preset = preset
        self.params = dict(params)
        self.seed = seed
        self.restart()

    def restart(self):
        from types import SimpleNamespace
        self.fx.clear()
        self.shake_amt = 0
        self.time = 0
        self.acc = 0
        self.finished_at = None
        self.rng = make_rng(self.seed)
        stage = self
        self.api = SimpleNamespace(
            W=W, H=H, cx=540, cy=960, rng=self.rng, fx=self.fx, thumb=self.thumb, ss=self.ss,
            shake=lambda a: setattr(stage, 'shake_amt', min(36, stage.shake_amt + a)),
            sound=lambda n, o=None: stage.audio.play(n, o, stage.time) if stage.audio else None,
        )
        self.sim = self.preset['create'](self.params, self.api)

    def update(self, dt):
        if not self.sim:
            return
        dt = min(dt, 0.05) * self.speed
        self.acc += dt
        n = 0
        while self.acc >= STEP and n < 24:
            self.sim.step(STEP)
            self.fx.step(STEP)
            self.time += STEP
            self.acc -= STEP
            n += 1
        if n >= 24:
            self.acc = 0
        self.shake_amt *= math.exp(-dt * 9)
        if self.sim.finished:
            if self.finished_at is None:
                self.finished_at = self.time
            elif self.settings['autoRestart'] and self.time - self.finished_at > 0.9:
                self.restart()

    def _bg_static(self):
        """Статичная подложка фона (градиент/сетка) — кэш, т.к. не зависит от времени."""
        bg = self.settings['bg']
        if bg in self._bg_cache:
            return self._bg_cache[bg]
        g = G(W, H, self.ss)
        g.rect(0, 0, W, H, fill='#000')
        if bg == 'violet':
            _radial(g, 540, 960, 50, 1100, [('#2a1250', 0), ('#12072a', 0.55), ('#000000', 1)])
        elif bg == 'space':
            _radial(g, 540, 960, 0, 1200, [('#0b1030', 0), ('#000000', 1)])
        elif bg == 'grid':
            g.rect(0, 0, W, H, fill='#05060a')
            for x in range(0, W + 1, 60):
                g.line(x, 0, x, H, 'rgba(139,92,246,0.14)', 1.5)
            for y in range(0, H + 1, 60):
                g.line(0, y, W, y, 'rgba(139,92,246,0.14)', 1.5)
        self._bg_cache[bg] = g
        return g

    def draw_bg(self, g):
        if self.settings['bg'] == 'black':
            return  # холст уже чёрный
        g.paste(self._bg_static(), 0, 0)
        if self.settings['bg'] == 'space':
            for x, y, s, ph in self.stars:
                g.set_alpha(0.35 + 0.65 * abs(math.sin(ph + self.time * 0.8)))
                g.rect(x, y, s, s, fill='#fff')
            g.set_alpha(1)

    def render_frame(self):
        """Полный кадр мира 1080×1920 (1×): bg → sim → fx → bloom → overlay."""
        g = G(W, H, self.ss)
        g.set_alpha(1)
        self.draw_bg(g)
        sh = self.shake_amt if self.shake_amt > 0.3 else 0
        shx = (self._jitter() - 0.5) * 2 * sh if sh else 0
        shy = (self._jitter() - 0.5) * 2 * sh if sh else 0
        g.offset(shx, shy)
        self.sim.render(g)
        frame = g.frame()                     # 1×, с антиалиасингом
        frame = self._add_fx(frame, shx, shy) # частицы ('lighter')
        frame = self._bloom(frame)            # свечение
        frame = self._overlay(frame)          # заголовок и счётчики
        return frame

    def _add_fx(self, frame, shx, shy):
        if not self.fx.p:
            return frame
        g = G(W, H, self.ss, color='#000')
        g.offset(shx, shy)
        # частицы рисуются на чёрном слое и складываются ('lighter'); редкие наложения
        # частиц друг на друга дают max вместо суммы — визуально неотличимо
        self.fx.render(g)
        fx1 = np.asarray(g.frame(), dtype=np.float32)
        base = np.asarray(frame, dtype=np.float32)
        return Image.fromarray(np.rint(base + fx1).clip(0, 255).astype(np.uint8))

    def _bloom(self, img):
        glow = self.settings['glow']
        if glow <= 0.01:
            return img
        w, h = img.size
        bw = max(8, round(w / 5)); bh = max(8, round(h / 5))
        # как canvas: drawImage в 1/5 при imageSmoothingQuality 'low' — точечная выборка (замерено в браузере), затем blur(2px)
        if w % 5 == 0 and h % 5 == 0:
            small = Image.fromarray(np.asarray(img)[2::5, 2::5])
        else:
            small = img.resize((bw, bh), Image.BILINEAR)
        small = small.filter(ImageFilter.GaussianBlur(2))
        up = small.resize((w, h), Image.BILINEAR)
        base = np.asarray(img, dtype=np.float32)
        glow_arr = np.asarray(up, dtype=np.float32) * glow
        return Image.fromarray(np.rint(base + glow_arr).clip(0, 255).astype(np.uint8))

    def _overlay(self, frame):
        st = self.settings
        gd = guide_of(st['area'])
        if not st['title'] and not (st['counters'] and self.sim.stats):
            return frame
        # оверлей в 1×: браузер рисует его на канвасе экспортного разрешения, текст PIL сглаживает сам
        ov = G(W, H, 1, mode='RGBA')
        ov.im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ov.d = ImageDraw.Draw(ov.im, 'RGBA')
        if st['title']:
            for i, ln in enumerate(_wrap(ov, st['title'], 960)):
                y = gd['y'] + 40 + i * 78
                ov.text(540, y, ln, 66, '#fff', weight=900, anchor='ma', family='Unbounded',
                        stroke_w=12, stroke_color='rgba(0,0,0,0.85)')
        if st['counters'] and self.sim.stats:
            pad, gap, hh = 26, 18, 68
            texts = [f'{k}: {v}' for k, v in self.sim.stats()]
            ws = [ov.measure(t, 38, weight=800) + pad * 2 for t in texts]
            total = sum(ws) + gap * (len(ws) - 1)
            x = 540 - total / 2
            y = gd['y'] + gd['h'] - 50 - hh
            for t, wi in zip(texts, ws):
                ov.round_rect(x, y, wi, hh, hh / 2, fill='rgba(10,10,14,0.72)',
                              stroke='rgba(167,139,250,0.75)', width=3)
                ov.text(x + pad, y + hh / 2 + 2, t, 38, '#fff', weight=800, anchor='lm')
                x += wi + gap
        frame = frame.convert('RGBA')
        frame.alpha_composite(ov.im)
        return frame

    def advance(self, seconds):
        """Мгновенная прокрутка симуляции (для тестов)."""
        for _ in range(round(seconds / STEP)):
            self.sim.step(STEP)
            self.fx.step(STEP)
            self.time += STEP

def _radial(g, cx, cy, r0, r1, stops):
    """Радиальный градиент как createRadialGradient(p0==p1==центр) — numpy по всему холсту."""
    ss = g.ss
    arr = np.asarray(g.im).astype(np.float32)
    hgt, wdt = arr.shape[:2]
    ys, xs = np.mgrid[0:hgt, 0:wdt]
    d = np.hypot(xs - cx * ss, ys - cy * ss)
    t = np.clip((d - r0 * ss) / (max(r1 - r0, 1e-6) * ss), 0, 1)
    col = np.zeros((hgt, wdt, 3), dtype=np.float32)
    done = np.zeros((hgt, wdt), dtype=bool)
    for (c0, s0), (c1, s1) in zip(stops, stops[1:]):
        m = (t >= s0) & (t <= s1) & ~done
        k = np.clip((t - s0) / max(s1 - s0, 1e-9), 0, 1)
        a = np.array(parse_color(c0)[:3], dtype=np.float32)
        b = np.array(parse_color(c1)[:3], dtype=np.float32)
        col[m] = a + k[m, None] * (b - a)
        done |= m
    col[~done] = parse_color(stops[-1][0])[:3]  # за последним стопом — цвет стопа
    g.im.paste(Image.fromarray(np.rint(col).clip(0, 255).astype(np.uint8)), (0, 0))

def _wrap(g, text, max_w):
    out = []
    for para in str(text).split('\n'):
        line = ''
        for w in para.split():
            t = line + ' ' + w if line else w
            if g.measure(t, 66, weight=900, family='Unbounded') > max_w and line:
                out.append(line)
                line = w
            else:
                line = t
        out.append(line)
    return out[:4]
