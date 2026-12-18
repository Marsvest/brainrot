# Холст: обёртка над PIL, заменяющая canvas 2D context из браузера.
# Антиалиасинг браузера имитируется суперсэмплингом: всё рисуется в SS раз крупнее
# жёсткими краями (PIL не сглаживает), затем кадр уменьшается с боксовым фильтром.
from PIL import Image, ImageDraw, ImageFont, ImageChops
from .color import hsl_rgb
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

class G:
    """Холст в мировых координатах w×h; рисование масштабируется на ss и сдвигается на (ox, oy).
    Сдвиг — аналог трансформации canvas (тряска камеры)."""

    def __init__(self, w, h, ss=1, color='#000', mode='RGB'):
        self.w, self.h, self.ss = w, h, ss
        self.ox = self.oy = 0.0
        self.im = Image.new(mode, (w * ss, h * ss), parse_color(color)[:3])
        self.d = ImageDraw.Draw(self.im, 'RGBA')
        self.alpha = 1.0
        self.add = None

    def lighter(self, on):
        """globalCompositeOperation = 'lighter': секция примитивов копится на чёрном слое и складывается с кадром.
        shortcut: примитивы внутри одной секции перекрываются по alpha-over, а не складываются, как каждый stroke в canvas
        (расходятся только точки пересечения линий); усложнять, если понадобится точность в местах пересечений."""
        if on:
            self.add = Image.new('RGB', self.im.size, (0, 0, 0))
            self.d0, self.d = self.d, ImageDraw.Draw(self.add, 'RGBA')
        elif self.add is not None:
            self.im = ImageChops.add(self.im if self.im.mode == 'RGB' else self.im.convert('RGB'), self.add)
            self.d = self.d0 = ImageDraw.Draw(self.im, 'RGBA')
            self.add = None

    def offset(self, dx, dy):
        self.ox, self.oy = dx, dy

    def set_alpha(self, a):
        self.alpha = a

    def _c(self, color):
        r, g, b, a = parse_color(color)
        return (r, g, b, max(0, min(255, round(a * self.alpha))))

    def _p(self, *vals):
        """Пары координат → экранные: ((x+ox)*ss, (y+oy)*ss)."""
        out = []
        it = iter(vals)
        for x, y in zip(it, it):
            out.append((x + self.ox) * self.ss)
            out.append((y + self.oy) * self.ss)
        return out

    def _s(self, v):
        return v * self.ss

    def circle(self, x, y, r, fill=None, stroke=None, width=1):
        # Контур canvas центрирован на окружности, а PIL рисует его внутри рамки — рамку шире на половину толщины.
        # Эллипс PIL шире круга на ~0.4 px устройства — рамку уже на 0.45 (замерено на точном покрытии),
        # но не уже 1 px устройства: вырожденные круги (короткие круглые концы линий) не должны инвертироваться.
        R = r + width / 2 if stroke is not None else r
        x0, y0, x1, y1 = self._p(x - R, y - R, x + R, y + R)
        inset = min(0.45, (x1 - x0 - 1) / 2, (y1 - y0 - 1) / 2)
        if inset > 0:
            x0 += inset; y0 += inset; x1 -= inset; y1 -= inset
            if x1 < x0:
                x0 = x1 = (x0 + x1) / 2
            if y1 < y0:
                y0 = y1 = (y0 + y1) / 2
        kw = {}
        if fill is not None:
            kw['fill'] = self._c(fill)
        if stroke is not None:
            kw['outline'] = self._c(stroke)
            kw['width'] = max(1, round(self._s(width)))
        self.d.ellipse([x0, y0, x1, y1], **kw)

    def rect(self, x, y, w, h, fill=None):
        # PIL заливает прямоугольник, включая пиксель правого/нижнего края, и отбрасывает дробную часть координат:
        # fillRect(x, y, w, h) в canvas — ровно [x, x+w]×[y, y+h], поэтому округляем к границам пикселей устройства
        x0, y0, x1, y1 = self._p(x, y, x + w, y + h)
        x0, x1 = round(x0), round(x1)
        y0, y1 = round(y0), round(y1)
        if x1 > x0 and y1 > y0:
            self.d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=self._c(fill))

    def stroke_rect(self, x, y, w, h, color, width=1):
        # strokeRect в canvas центрирует контур на сторонах прямоугольника, а PIL рисует его внутри рамки —
        # расширяем рамку на половину толщины и округляем к границам пикселей устройства
        wd = max(1, round(self._s(width)))
        x0, y0, x1, y1 = self._p(x, y, x + w, y + h)
        self.d.rectangle([round(x0 - wd / 2), round(y0 - wd / 2), round(x1 + wd / 2) - 0.01, round(y1 + wd / 2) - 0.01],
                         outline=self._c(color), width=wd)

    def round_rect(self, x, y, w, h, r, fill=None, stroke=None, width=1):
        # как rect: правый/нижний край — строго по границе, без «включительного» пикселя PIL
        x0, y0, x1, y1 = self._p(x, y, x + w, y + h)
        x0, x1 = round(x0), round(x1)
        y0, y1 = round(y0), round(y1)
        if x1 <= x0 or y1 <= y0:
            return
        kw = {}
        if fill is not None:
            kw['fill'] = self._c(fill)
        if stroke is not None:
            kw['outline'] = self._c(stroke)
            kw['width'] = max(1, round(self._s(width)))
        self.d.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], radius=self._s(r), **kw)

    def line(self, x1, y1, x2, y2, color, width=1, cap='butt'):
        w = max(1, round(self._s(width)))
        self.d.line(self._p(x1, y1, x2, y2), fill=self._c(color), width=w)
        if cap == 'round':
            r = width / 2
            self.circle(x1, y1, r, fill=color)
            self.circle(x2, y2, r, fill=color)

    def polyline(self, pts, color, width=1, cap='butt'):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self.line(x1, y1, x2, y2, color, width, cap)

    def arc(self, cx, cy, R, a0, a1, color, width=1):
        """Дуга по часовой от a0 до a1 (радианы, как canvas.arc)."""
        import math
        p = self._p(cx - R, cy - R, cx + R, cy + R)
        self.d.arc(p, math.degrees(a0), math.degrees(a1), fill=self._c(color),
                   width=max(1, round(self._s(width))))

    def ellipse(self, cx, cy, rx, ry, fill=None):
        x0, y0, x1, y1 = self._p(cx - rx, cy - ry, cx + rx, cy + ry)
        inset = min(0.45, (x1 - x0 - 1) / 2, (y1 - y0 - 1) / 2)
        if inset > 0:
            x0 += inset; y0 += inset; x1 -= inset; y1 -= inset
            if x1 < x0:
                x0 = x1 = (x0 + x1) / 2
            if y1 < y0:
                y0 = y1 = (y0 + y1) / 2
        self.d.ellipse([x0, y0, x1, y1], fill=self._c(fill))

    def polygon(self, pts, fill=None):
        self.d.polygon(self._p(*[c for pt in pts for c in pt]), fill=self._c(fill))

    def paste(self, img, x, y):
        """Изображение (мировые пиксели) — как drawImage. RGBA-слои компонуются с альфой."""
        x0 = round((x + self.ox) * self.ss); y0 = round((y + self.oy) * self.ss)
        im = img.im
        if img.ss != self.ss:
            im = im.resize((round(img.w * self.ss), round(img.h * self.ss)), Image.BILINEAR)
        W, H = self.im.size
        bx0, by0 = max(0, x0), max(0, y0)
        bx1, by1 = min(W, x0 + im.width), min(H, y0 + im.height)
        if bx1 <= bx0 or by1 <= by0:
            return
        box = (bx0 - x0, by0 - y0, bx1 - x0, by1 - y0)
        if getattr(img, 'premul', False):
            # canvas хранит premultiplied-пиксели: out = src + dst·(1 − a). Целочисленные операции PIL (uint8):
            # вариант на numpy/float32 стоил 3.3 с на кадр при ss=8
            src = im.crop(box)
            inv = src.getchannel('A').point(lambda v: 255 - v)
            dst = self.im.crop((bx0, by0, bx1, by1)).convert('RGB')
            out = ImageChops.add(src.convert('RGB'), ImageChops.multiply(dst, Image.merge('RGB', (inv, inv, inv))))
            self.im.paste(out, (bx0, by0))
            return
        if im.mode == 'RGBA':
            region = self.im.crop((bx0, by0, bx1, by1)).convert('RGBA')
            region.alpha_composite(im.crop(box))
            self.im.paste(region.convert(self.im.mode), (bx0, by0))
        else:
            self.im.paste(im, (x0, y0))

    def text(self, x, y, s, size, color, weight=400, italic=False,
             anchor='la', stroke_w=0, stroke_color=None, max_w=None, family='Inter'):
        f = load_font(size * self.ss, weight, italic, family)
        if max_w:
            while self.d.textlength(str(s), font=f) > max_w * self.ss and size > 6:
                size *= 0.96
                f = load_font(size * self.ss, weight, italic, family)
        kw = {}
        if stroke_w:
            kw['stroke_width'] = max(1, round(stroke_w * self.ss))
            kw['stroke_fill'] = self._c(stroke_color)
        at = (self._s(x + self.ox), self._s(y + self.oy))
        fill = self._c(color)
        if italic and family in _WEB_FONTS and os.path.exists(_WEB_FONTS[family]):
            self._oblique_text(at, str(s), f, fill, anchor, kw)
            return
        self.d.text(at, str(s), font=f, fill=fill, anchor=anchor, **kw)

    def _oblique_text(self, at, s, f, fill, anchor, kw):
        """Синтетический курсив как в браузере (font-synthesis: style): прямой шрифт + наклон ~14°.
        Текст рисуется непрозрачно и наклоняется в премультиплицированном слое (иначе тёмная кайма),
        альфа применяется маской при вставке."""
        sx, sy = at
        bb = self.d.textbbox((0, 0), s, font=f, anchor=anchor, **kw)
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
        self.im.paste(layer, (round(sx - ox - k * (base - oy)), round(sy - oy)), mask)

    def measure(self, s, size, weight=400, italic=False, family='Inter'):
        return self.d.textlength(str(s), font=load_font(size * self.ss, weight, italic, family)) / self.ss

    def frame(self):
        """Уменьшение SS→1× (боксовый фильтр ≈ антиалиасинг canvas)."""
        if self.ss == 1:
            return self.im.copy()
        return self.im.resize((self.w, self.h), Image.BOX)

class Board:
    """Накопительный оффскрин пресета (canvas-элемент в браузере). Рисуется в 'lighter' — цвета складываются.
    Буфер хранится премультиплицированным, как пиксели canvas."""
    premul = True

    def __init__(self, w, h, ss=1):
        self.w, self.h, self.ss = w, h, ss
        self.buf = np.zeros((h * ss, w * ss, 4), dtype=np.uint8)  # premultiplied RGBA, прозрачный

    @property
    def im(self):
        return Image.fromarray(self.buf)

    def line(self, x1, y1, x2, y2, color, width=1, cap='round'):
        ss = self.ss
        xa, ya = x1 * ss, y1 * ss
        xb, yb = x2 * ss, y2 * ss
        pad = width * ss / 2 + 1
        x0i = max(0, int(min(xa, xb) - pad)); y0i = max(0, int(min(ya, yb) - pad))
        x1i = min(self.w * ss, int(max(xa, xb) + pad) + 1); y1i = min(self.h * ss, int(max(ya, yb) + pad) + 1)
        bw, bh = x1i - x0i, y1i - y0i
        if bw <= 0 or bh <= 0:
            return
        layer = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer, 'RGBA')
        rgba = parse_color(color)
        w = max(1, round(width * ss))
        d.line([xa - x0i, ya - y0i, xb - x0i, yb - y0i], fill=rgba, width=w)
        if cap == 'round':
            r = w / 2
            for px, py in ((xa - x0i, ya - y0i), (xb - x0i, yb - y0i)):
                d.ellipse([px - r, py - r, px + r, py + r], fill=rgba)
        # 'lighter': складываются premultiplied-цвет и альфа (с насыщением)
        src = np.asarray(layer, dtype=np.float32)
        src[..., :3] = np.rint(src[..., :3] * (src[..., 3:4] / 255))
        reg = self.buf[y0i:y1i, x0i:x1i].astype(np.float32) + src
        self.buf[y0i:y1i, x0i:x1i] = np.minimum(reg, 255).astype(np.uint8)

    def fade(self, f):
        """source-over чёрным с альфой f (fillRect в canvas): a8 = round(f·255), затем
        round(v·(255−a8)/255); альфа растёт: a8 + round(a·(255−a8)/255). Формулы замерены в браузере."""
        a8 = int(np.rint(min(1.0, f) * 255))
        b = self.buf.astype(np.float32)
        k = (255 - a8) / 255
        self.buf[..., :3] = np.clip(np.rint(b[..., :3] * k), 0, 255)
        self.buf[..., 3] = np.minimum(255, a8 + np.rint(b[..., 3] * k))
