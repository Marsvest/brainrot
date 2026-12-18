# Общие помощники для пресетов.
import math


def banner(g, x, y, text, color):
    g.text(x, y, text, 72, color, weight=900, anchor='mm', family='Unbounded',
           stroke_w=10, stroke_color='rgba(0,0,0,0.8)')


def js_round(x):
    """Math.round из JS: половина всегда вверх (Python round() на .5 ловит к чётности)."""
    return math.floor(x + 0.5)


def round_arc(g, cx, cy, r, a0, a1, color, width, caps=True):
    """Дуга с круглыми концами (canvas lineCap='round'; PIL умеет только плоские), caps=False — плоские концы
    (lineCap='butt' по умолчанию). Кольцевой сектор заполняется полигоном: PIL рисует arc(width) по пиксель
    ширины за проход, на толстых кольцах это в ~6 раз медленнее."""
    half = width / 2
    # шаг по углу — из хорды: её прогиб r·θ²/8 < ~0.15px
    n = max(2, math.ceil((a1 - a0) * math.sqrt(max(r, 1) / 1.2)) + 1)
    ang = [a0 + (a1 - a0) * i / (n - 1) for i in range(n)]
    ri = max(0.0, r - half)
    pts = [(cx + math.cos(a) * (r + half), cy + math.sin(a) * (r + half)) for a in ang]
    pts += [(cx + math.cos(a) * ri, cy + math.sin(a) * ri) for a in reversed(ang)]
    g.polygon(pts, fill=color)
    if caps:
        for a in (a0, a1):
            g.circle(cx + math.cos(a) * r, cy + math.sin(a) * r, half, fill=color)
