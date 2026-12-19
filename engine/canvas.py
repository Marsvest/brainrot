# Холст: замена canvas 2D context из браузера. Кадр — numpy-буфер device-пикселей (мир × ss).
# Фигуры с точным покрытием (engine.raster) смешиваются в буфер по одной и с математикой canvas,
# поэтому 'lighter' складывает и пересечения примитивов. Текст и полигоны — PIL в копии своей
# области (сглаживаются уменьшением кадра SS→1×).
from PIL import Image, ImageDraw, ImageFont
from .color import hsl_rgb
from . import raster
import math
import os
import numpy as np


def parse_color(c):
    """'#hex' / 'hsla(...)' / 'rgba(...)' / 'rgb(...)' → (r,g,b,a 0..255)."""
    if isinstance(c, (tuple, list)):
        return (*c, 255) if len(c) == 3 else tuple(c)
    s = str(c).strip()
    if s.startswith('#'):
        h = s[1:]
        if len(h) == 3:
            h = ''.join(x * 2 for x in h)
        n = int(h, 16)
        return (n >> 16 & 255, n >> 8 & 255, n & 255, 255)
    if '(' in s:
        body = s[s.index('(') + 1:s.rindex(')')]
        parts = [p.strip() for p in body.split(',')]
        if s.startswith('hsla'):
            r, g, b = hsl_rgb(float(parts[0]), float(parts[1].rstrip('%')), float(parts[2].rstrip('%')))
            a = round(float(parts[3]) * 255) if len(parts) > 3 else 255
            return (r, g, b, a)
        if s.startswith(('rgb', 'rgba')):
            vals = [int(float(p)) for p in parts[:3]]
            a = round(float(parts[3]) * 255) if len(parts) > 3 else 255
            return (*vals, a)
    raise ValueError(f'непонятный цвет: {c!r}')


_FONT_DIRS = [
    r'C:\Windows\Fonts',
    '/usr/share/fonts/truetype/msttcorefonts',
    '/usr/share/fonts/truetype/dejavu',
    '/System/Library/Fonts',
    '/Library/Fonts',
]


def _find_font(name):
    for d in _FONT_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return None


# Шрифты JS-версии (вариативные; скачивает fetch_fonts.py). Без них текст набирается Arial.
_WEB_FONTS = {
    'Inter': os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts', 'Inter[opsz,wght].ttf'),
    'Unbounded': os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts', 'Unbounded[wght].ttf'),
}

_FONTS = {}


def load_font(size, weight=400, italic=False, family='Inter'):
    key = (round(size), weight, italic, family)
    if key in _FONTS:
        return _FONTS[key]
    web = _WEB_FONTS.get(family)
    if web and os.path.exists(web):
        f = ImageFont.truetype(web, round(size))
        # Weight — насыщенность начертания; Optical size браузер подбирает по размеру набора
        axes = []
        for a in f.get_variation_axes():
            n = a['name'].decode() if isinstance(a['name'], bytes) else str(a['name'])
            v = size if 'Optical' in n else weight
            axes.append(max(a['minimum'], min(a['maximum'], v)))
        f.set_variation_by_axes(axes)
    else:
        bold = weight >= 700
        names = {
            (True, True): ['arialbi.ttf', 'DejaVuSans-BoldOblique.ttf'],
            (True, False): ['arialbd.ttf', 'DejaVuSans-Bold.ttf'],
            (False, True): ['ariali.ttf', 'DejaVuSans-Oblique.ttf'],
            (False, False): ['arial.ttf', 'DejaVuSans.ttf'],
        }[(bold, italic)]
        path = None
        for n in names:
            path = _find_font(n)
            if path:
                break
        f = ImageFont.truetype(path, round(size)) if path else ImageFont.load_default(round(size))
    _FONTS[key] = f
    return f


_SCRATCH = ImageDraw.Draw(Image.new('RGB', (1, 1)))  # для замеров текста (пиксели не нужны)


def _clip(y0, x0, shape, size):
    """Пересечь тайл (y0, x0, shape) с холстом size=(H, W) → координаты вставки или None."""
    H, W = size
    y1, x1 = min(y0 + shape[0], H), min(x0 + shape[1], W)
    y0, x0 = max(y0, 0), max(x0, 0)
    return (y0, x0, y1, x1) if y1 > y0 and x1 > x0 else None


class G:
    """Холст в мировых координатах w×h; рисование масштабируется на ss и сдвигается на (ox, oy).
    Сдвиг — аналог трансформации canvas (тряска камеры)."""

    def __init__(self, w, h, ss=1, color='#000'):
        self.w, self.h, self.ss = w, h, ss
        self.ox = self.oy = 0.0
        self.buf = np.empty((h * ss, w * ss, 3), np.uint8)
        self.buf[:] = parse_color(color)[:3]
        self.alpha = 1.0
        self.add = False

    @property
    def im(self):
        """Кадр как PIL-изображение (копия)."""
        return Image.fromarray(self.buf)

    def lighter(self, on):
        """globalCompositeOperation = 'lighter': примитивы складываются с кадром насыщаясь."""
        self.add = bool(on)

    def offset(self, dx, dy):
        self.ox, self.oy = dx, dy

    def set_alpha(self, a):
        self.alpha = a

    def _c(self, color):
        r, g, b, a = parse_color(color)
        return (r, g, b, max(0, min(255, round(a * self.alpha))))

    def _put(self, tile, color):
        """Фигуру с покрытием tile=(y0, x0, cov) наложить цветом: source-over или 'lighter'."""
        if tile is None or color is None:
            return
        box = _clip(tile[0], tile[1], tile[2].shape, self.buf.shape[:2])
        if box is None:
            return
        y0, x0, y1, x1 = box
        f = tile[2][y0 - tile[0]:y1 - tile[0], x0 - tile[1]:x1 - tile[1]]
        r, g, b, a = parse_color(color)
        f = f * (a * self.alpha / 255)
        dst = self.buf[y0:y1, x0:x1]
        src = f[..., None] * (r, g, b)
        dst[:] = np.rint(np.minimum(dst + src, 255) if self.add else src + dst * (1 - f[..., None])).astype(np.uint8)

    # ---- фигуры с точным покрытием ----
    def circle(self, x, y, r, fill=None, stroke=None, width=1):
        X, Y, R = (x + self.ox) * self.ss, (y + self.oy) * self.ss, r * self.ss
        if fill is not None:
            self._put(raster.disc(X, Y, R), fill)
        if stroke is not None:
            self._put(raster.ring(X, Y, R, width * self.ss), stroke)

    def ellipse(self, cx, cy, rx, ry, fill=None, rot=0.0):
        ss = self.ss
        self._put(raster.ellipse((cx + self.ox) * ss, (cy + self.oy) * ss, rx * ss, ry * ss, rot), fill)

    def rect(self, x, y, w, h, fill=None):
        ss = self.ss
        self._put(raster.rect((x + self.ox) * ss, (y + self.oy) * ss,
                              (x + w + self.ox) * ss, (y + h + self.oy) * ss), fill)

    def stroke_rect(self, x, y, w, h, color, width=1):
        # strokeRect: контур по сторонам прямоугольника, половина толщины наружу и внутрь
        ss, k = self.ss, width / 2
        outer = raster.rect((x - k + self.ox) * ss, (y - k + self.oy) * ss,
                            (x + w + k + self.ox) * ss, (y + h + k + self.oy) * ss)
        inner = raster.rect((x + k + self.ox) * ss, (y + k + self.oy) * ss,
                            (x + w - k + self.ox) * ss, (y + h - k + self.oy) * ss)
        if inner is not None and outer is not None:
            y0, x0, cov = inner
            v = outer[2]
            v[y0 - outer[0]:y0 - outer[0] + cov.shape[0], x0 - outer[1]:x0 - outer[1] + cov.shape[1]] -= cov
        self._put(outer, color)

    def line(self, x1, y1, x2, y2, color, width=1, cap='butt'):
        ss = self.ss
        self._put(raster.capsule((x1 + self.ox) * ss, (y1 + self.oy) * ss,
                                 (x2 + self.ox) * ss, (y2 + self.oy) * ss, width * ss / 2, cap == 'round'), color)

    def polyline(self, pts, color, width=1, cap='butt'):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self.line(x1, y1, x2, y2, color, width, cap)

    def arc(self, cx, cy, r, a0, a1, color, width=1, caps=True):
        """Дуга по часовой от a0 до a1 (радианы); caps — круглые концы (lineCap='round')."""
        X, Y = (cx + self.ox) * self.ss, (cy + self.oy) * self.ss
        R, half = r * self.ss, width * self.ss / 2
        if a1 - a0 >= 2 * math.pi - 1e-9:  # полная окружность
            return self._put(raster.ring(X, Y, R, width * self.ss), color)
        n = max(1, math.ceil((a1 - a0) / math.pi))  # клин в raster.arc меньше развёрнутого угла
        for i in range(n):
            b0, b1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            c = caps if n == 1 else (caps and i == 0, caps and i == n - 1)
            self._put(raster.arc(X, Y, R, half, b0, b1, c), color)

    # ---- примитивы PIL: рисуются в копии своей области ----
    def _tile(self, box):
        """Копия области кадра (device-пиксели) для PIL-примитива: → (im, draw, x0, y0) или None."""
        x0, y0, x1, y1 = (int(math.floor(v)) for v in box)
        box = _clip(y0 - 1, x0 - 1, (y1 - y0 + 2, x1 - x0 + 2), self.buf.shape[:2])
        if box is None:
            return None
        y0, x0, y1, x1 = box
        im = Image.new('RGB', (x1 - x0, y1 - y0)) if self.add else Image.fromarray(self.buf[y0:y1, x0:x1])
        return im, ImageDraw.Draw(im, 'RGBA'), x0, y0

    def _back(self, t):
        im, _, x0, y0 = t
        dst = self.buf[y0:y0 + im.height, x0:x0 + im.width]
        a = np.asarray(im)
        dst[:] = np.minimum(dst + a, 255) if self.add else a

    def polygon(self, pts, fill=None):
        if len(pts) < 3:
            return
        ss = self.ss
        dev = [((x + self.ox) * ss, (y + self.oy) * ss) for x, y in pts]
        t = self._tile((min(p[0] for p in dev), min(p[1] for p in dev), max(p[0] for p in dev), max(p[1] for p in dev)))
        if t:
            t[1].polygon([(x - t[2], y - t[3]) for x, y in dev], fill=self._c(fill))
            self._back(t)

    def round_rect(self, x, y, w, h, r, fill=None, stroke=None, width=1):
        ss = self.ss
        kw = {}
        if fill is not None:
            kw['fill'] = self._c(fill)
        if stroke is not None:
            kw['outline'] = self._c(stroke)
            kw['width'] = max(1, round(self._s(width)))
        x0, y0, x1, y1 = (x + self.ox) * ss, (y + self.oy) * ss, (x + w + self.ox) * ss, (y + h + self.oy) * ss
        t = self._tile((x0, y0, x1, y1))
        if t:
            # правый/нижний край — по границе, без «включительного» пикселя PIL
            t[1].rounded_rectangle([round(x0) - t[2], round(y0) - t[3], round(x1) - 1 - t[2], round(y1) - 1 - t[3]],
                                   radius=self._s(r), **kw)
            self._back(t)

    def _s(self, v):
        return v * self.ss

    def paste(self, img, x, y):
        """Изображение (G, Board или держатель {im, ss, w, h}) — как drawImage."""
        ss = self.ss
        src = getattr(img, 'buf', None)
        if src is None:
            src = np.asarray(img.im)
        if img.ss != ss:
            src = np.asarray(Image.fromarray(src).resize((round(img.w * ss), round(img.h * ss)), Image.BILINEAR))
        px, py = round((x + self.ox) * ss), round((y + self.oy) * ss)
        box = _clip(py, px, src.shape[:2], self.buf.shape[:2])
        if box is None:
            return
        y0, x0, y1, x1 = box
        src = src[y0 - py:y1 - py, x0 - px:x1 - px].astype(np.float64)
        dst = self.buf[y0:y1, x0:x1]
        if src.shape[2] == 3:
            dst[:] = src
            return
        f = src[..., 3:4] / 255
        # Board хранит premultiplied-пиксели: out = src + dst·(1 − a); PIL-картинки — обычная альфа
        out = src[..., :3] + dst * (1 - f) if getattr(img, 'premul', False) else src[..., :3] * f + dst * (1 - f)
        dst[:] = np.rint(out).astype(np.uint8)

    def text(self, x, y, s, size, color, weight=400, italic=False,
             anchor='la', stroke_w=0, stroke_color=None, max_w=None, family='Inter'):
        ss = self.ss
        s = str(s)
        f = load_font(size * ss, weight, italic, family)
        if max_w:
            while _SCRATCH.textlength(s, font=f) > max_w * ss and size > 6:
                size *= 0.96
                f = load_font(size * ss, weight, italic, family)
        kw = {}
        if stroke_w:
            kw['stroke_width'] = max(1, round(stroke_w * ss))
        at = ((x + self.ox) * ss, (y + self.oy) * ss)
        fill = self._c(color)
        if italic and family in _WEB_FONTS and os.path.exists(_WEB_FONTS[family]):
            return self._oblique_text(at, s, f, fill, anchor, kw)
        bb = _SCRATCH.textbbox(at, s, font=f, anchor=anchor, **kw)
        if stroke_w:
            kw['stroke_fill'] = self._c(stroke_color)
        t = self._tile(bb)
        if t:
            t[1].text((at[0] - t[2], at[1] - t[3]), s, font=f, fill=fill, anchor=anchor, **kw)
            self._back(t)

    def _oblique_text(self, at, s, f, fill, anchor, kw):
        """Синтетический курсив как в браузере (font-synthesis: style): прямой шрифт + наклон ~14°.
        Текст рисуется непрозрачно и наклоняется в премультиплицированном слое (иначе тёмная кайма),
        альфа применяется маской при вставке."""
        sx, sy = at
        bb = _SCRATCH.textbbox((0, 0), s, font=f, anchor=anchor, **kw)
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        pad = int(h * 0.3) + 2
        ox, oy = pad - bb[0], pad - bb[1]  # позиция якоря внутри слоя
        layer = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        kw2 = {k: (v[:3] + (255,)) if k == 'stroke_fill' else v for k, v in kw.items()}
        ImageDraw.Draw(layer, 'RGBA').text((ox, oy), s, font=f, fill=fill[:3] + (255,), anchor=anchor, **kw2)
        k = 0.25
        base = pad + h  # наклон вокруг нижней кромки текста
        layer = layer.convert('RGBa').transform(
            (layer.width + int(h * k) + 1, layer.height), Image.AFFINE, (1, k, -k * base, 0, 1, 0),
            resample=Image.BICUBIC).convert('RGBA')
        mask = layer.getchannel('A')
        if fill[3] < 255:
            mask = mask.point(lambda v: v * fill[3] // 255)
        box = _clip(round(sy - oy), round(sx - ox - k * (base - oy)), (layer.height, layer.width), self.buf.shape[:2])
        if box is None:
            return
        y0, x0, y1, x1 = box
        ly, lx = y0 - round(sy - oy), x0 - round(sx - ox - k * (base - oy))
        f = np.asarray(mask, dtype=np.float64)[ly:ly + y1 - y0, lx:lx + x1 - x0][..., None] / 255
        dst = self.buf[y0:y1, x0:x1]
        src = np.asarray(layer, dtype=np.float64)[ly:ly + y1 - y0, lx:lx + x1 - x0, :3]
        dst[:] = np.rint(np.minimum(dst + src * f, 255) if self.add else src * f + dst * (1 - f)).astype(np.uint8)

    def measure(self, s, size, weight=400, italic=False, family='Inter'):
        return _SCRATCH.textlength(str(s), font=load_font(size * self.ss, weight, italic, family)) / self.ss

    def frame(self):
        """Уменьшение SS→1× (боксовый фильтр)."""
        im = Image.fromarray(self.buf)
        return im if self.ss == 1 else im.resize((self.w, self.h), Image.BOX)


class Board:
    """Накопительный оффскрин пресета (canvas-элемент в браузере). Буфер premultiplied RGBA, как пиксели canvas."""
    premul = True

    def __init__(self, w, h, ss=1):
        self.w, self.h, self.ss = w, h, ss
        self.buf = np.zeros((h * ss, w * ss, 4), np.uint8)

    @property
    def im(self):
        return Image.fromarray(self.buf)

    def _put(self, tile, color, mode='over'):
        """Наложить фигуру с покрытием: 'over' (source-over), 'lighter', 'out' (destination-out)."""
        if tile is None:
            return
        box = _clip(tile[0], tile[1], tile[2].shape, self.buf.shape[:2])
        if box is None:
            return
        y0, x0, y1, x1 = box
        f = tile[2][y0 - tile[0]:y1 - tile[0], x0 - tile[1]:x1 - tile[1]].astype(np.float64)
        if mode == 'out':
            dst = self.buf[y0:y1, x0:x1]
            dst[:] = np.rint(dst * (1 - f[..., None])).astype(np.uint8)
            return
        r, g, b, a = parse_color(color)
        f = f * (a / 255)
        src = np.concatenate([f[..., None] * (r, g, b), (f * 255)[..., None]], axis=-1)
        dst = self.buf[y0:y1, x0:x1].astype(np.float64)
        out = np.minimum(dst + src, 255) if mode == 'lighter' else src + dst * (1 - f[..., None])
        self.buf[y0:y1, x0:x1] = np.rint(out).astype(np.uint8)

    def line(self, x1, y1, x2, y2, color, width=1, cap='round'):
        ss = self.ss
        self._put(raster.capsule(x1 * ss, y1 * ss, x2 * ss, y2 * ss, width * ss / 2, cap == 'round'), color, 'lighter')

    def circle(self, x, y, r, color, mode='over'):
        ss = self.ss
        self._put(raster.disc(x * ss, y * ss, r * ss), color, mode)

    def erase(self, x, y, r):
        """destination-out кругом."""
        ss = self.ss
        self._put(raster.disc(x * ss, y * ss, r * ss), None, 'out')

    def fade(self, f):
        """source-over чёрным с альфой f (fillRect в canvas): a8 = round(f·255), затем
        round(v·(255−a8)/255); альфа растёт: a8 + round(a·(255−a8)/255). Формулы замерены в браузере."""
        a8 = int(np.rint(min(1.0, f) * 255))
        b = self.buf.astype(np.float32)
        k = (255 - a8) / 255
        self.buf[..., :3] = np.clip(np.rint(b[..., :3] * k), 0, 255)
        self.buf[..., 3] = np.minimum(255, a8 + np.rint(b[..., 3] * k))
