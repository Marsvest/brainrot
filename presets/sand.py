# Песочные часы: порция src/presets/sand.js.
import math
from types import SimpleNamespace
from PIL import Image
from engine.stage import Sim
from engine.color import palette, PALETTE_OPTIONS, hex_to_rgb
from presets.common import js_round


def sand_create(p, api):
    cx, cy, rng = api.cx, api.cy, api.rng
    cs = p['cell']
    GW = js_round(p['width'] / cs); GH = js_round(p['height'] / cs) & ~1
    half = GH // 2; neck = max(1, round(p['neck']))
    mask = [0] * (GW * GH)
    hw = [0.0] * GH
    for y in range(GH):
        d = abs(y + 0.5 - half) / half
        hw[y] = neck / 2 + (GW / 2 - 1 - neck / 2) * d ** p['curve']
        for x in range(GW):
            if abs(x + 0.5 - GW / 2) <= hw[y]:
                mask[y * GW + x] = 1
    grid = [0] * (GW * GH)
    # наполняем верхнюю колбу слоями
    cols = []
    for i in range(max(1, p['layers'])):
        r, g, b = hex_to_rgb(palette(p['palette'], i / max(1, p['layers'])))
        cols.append(((255 << 24) | (b << 16) | (g << 8) | r) & 0xFFFFFFFF)
    start_y = math.floor(half * (1 - p['fill']))
    total = 0
    for y in range(start_y, half - 1):
        layer = math.floor(((y - start_y) / (half - 1 - start_y)) * len(cols))
        for x in range(GW):
            if mask[y * GW + x]:
                c = cols[min(len(cols) - 1, layer)]
                # лёгкий шум яркости
                k = 0.85 + rng() * 0.15
                c = ((255 << 24) | (int(((c >> 16) & 255) * k) << 16) | (int(((c >> 8) & 255) * k) << 8) | int((c & 255) * k)) & 0xFFFFFFFF
                grid[y * GW + x] = c
                total += 1
    t = 0; flips = 0; still = 0; rot = 0.0; flipping = 0.0; moved = 0; acc = 0
    W = GW * cs; H = GH * cs

    def tick():
        nonlocal moved
        moved = 0
        direction = rng() < 0.5
        xs = range(GW) if direction else range(GW - 1, -1, -1)
        for y in range(GH - 2, -1, -1):
            row = y * GW; below = row + GW
            for x in xs:
                c = grid[row + x]
                if not c:
                    continue
                if mask[below + x] and not grid[below + x]:
                    grid[below + x] = c; grid[row + x] = 0; moved += 1
                    continue
                s = 1 if rng() < 0.5 else -1
                for dx in (s, -s):
                    nx = x + dx
                    if nx < 0 or nx >= GW:
                        continue
                    if mask[below + nx] and not grid[below + nx] and not grid[row + nx]:
                        grid[below + nx] = c; grid[row + x] = 0; moved += 1
                        break
    sim = Sim()  # finished всегда False: часы бесконечны

    def step(h):
        nonlocal t, flips, still, rot, flipping, acc
        t += h
        if flipping > 0:
            flipping -= h
            rot = math.pi * (1 - max(0, flipping) / 1.1)
            if flipping <= 0:
                grid.reverse(); rot = 0; flips += 1; still = 0
                api.sound('thud', {'v': 0.8})
            return
        acc += h * 60 * p['speed']
        while acc >= 1:
            acc -= 1
            tick()
            if moved:
                if rng() < 0.15:
                    api.sound('tick', {'i': 9, 'v': 0.15})
                still = 0
            else:
                still += 1
        if still > 60 and p['flip']:
            flipping = 1.1
            api.sound('note', {'i': 7})
            api.shake(2)

    def render(g):
        # песок → RGBA-картинка (упаковка как в ImageData: r, g, b, a по байтам)
        buf = bytearray(4 * GW * GH)
        for i, c in enumerate(grid):
            if c:
                j = 4 * i
                buf[j] = c & 255; buf[j + 1] = (c >> 8) & 255; buf[j + 2] = (c >> 16) & 255; buf[j + 3] = 255
        img = Image.frombytes('RGBA', (GW, GH), bytes(buf))
        scaled = img.resize((W, H), Image.NEAREST)  # imageSmoothingEnabled = false
        if rot:
            scaled = scaled.rotate(math.degrees(-rot), resample=Image.NEAREST, expand=True)
        g.paste(SimpleNamespace(im=scaled, ss=1, w=scaled.width, h=scaled.height),
                cx - scaled.width / 2, cy - scaled.height / 2)
        # контур колбы (рисуется в повёрнутой системе координат)
        ca = math.cos(rot); sa = math.sin(rot)

        def rp(x, y):
            return (cx + x * ca - y * sa, cy + x * sa + y * ca)
        g.set_alpha(0.85)
        pts = []
        for y in range(0, GH + 1, 2):
            pts.append(rp(-W / 2 + (GW / 2 - hw[min(GH - 1, y)] - 0.6) * cs, -H / 2 + y * cs))
        for y in range(GH, -1, -2):
            pts.append(rp(-W / 2 + (GW / 2 + hw[min(GH - 1, y)] + 0.6) * cs, -H / 2 + y * cs))
        g.polyline(pts + pts[:1], p['glass'], 6, cap='round')
        g.set_alpha(1)
        for yy in (-H / 2 - 30, H / 2):
            corners = [rp(-W / 2 - 30, yy), rp(-W / 2 + W + 30, yy),
                       rp(-W / 2 + W + 30, yy + 30), rp(-W / 2 - 30, yy + 30)]
            g.polygon(corners, fill='#8a5a2b')
            g.polyline(corners + corners[:1], '#d9a066', 4, cap='round')

    def stats():
        top = 0
        for i in range(half * GW):
            if grid[i]:
                top += 1
        return [['Сверху', str(js_round((top / max(1, total)) * 100)) + '%'], ['Переворотов', flips]]

    sim.step = step; sim.render = render; sim.stats = stats
    return sim


SAND = {
    'id': 'sand',
    'cat': 'art',
    'isNew': True,
    'title': 'Песочные часы',
    'desc': 'Разноцветный песок пересыпается через горлышко слоями, а потом часы переворачиваются. Бесконечно.',
    'params': [
        {'key': 'cell', 'label': 'Размер песчинки', 'type': 'range', 'min': 3, 'max': 12, 'step': 1, 'def': 6, 'rand': [4, 8]},
        {'key': 'neck', 'label': 'Ширина горлышка', 'type': 'range', 'min': 1, 'max': 12, 'step': 1, 'def': 3, 'unit': 'пес.', 'rand': [2, 5]},
        {'key': 'width', 'label': 'Ширина часов', 'type': 'range', 'min': 400, 'max': 900, 'step': 10, 'def': 720, 'rand': [560, 820]},
        {'key': 'height', 'label': 'Высота часов', 'type': 'range', 'min': 600, 'max': 1150, 'step': 10, 'def': 1050},
        {'key': 'fill', 'label': 'Сколько песка', 'type': 'range', 'min': 0.3, 'max': 0.95, 'step': 0.01, 'def': 0.8},
        {'key': 'speed', 'label': 'Скорость', 'type': 'range', 'min': 1, 'max': 6, 'step': 1, 'def': 2, 'unit': '×'},
        {'key': 'layers', 'label': 'Цветных слоёв', 'type': 'range', 'min': 1, 'max': 30, 'step': 1, 'def': 10, 'rand': [4, 18]},
        {'key': 'palette', 'label': 'Палитра', 'type': 'select', 'def': 'rainbow', 'options': PALETTE_OPTIONS},
        {'key': 'curve', 'label': 'Изгиб колбы', 'type': 'range', 'min': 0.4, 'max': 1.6, 'step': 0.05, 'def': 0.75},
        {'key': 'flip', 'label': 'Переворачивать', 'type': 'toggle', 'def': True},
        {'key': 'glass', 'label': 'Цвет стекла', 'type': 'color', 'def': '#cfe8ff'},
    ],
    'create': sand_create,
}
