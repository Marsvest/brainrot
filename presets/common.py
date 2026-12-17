# Общие помощники для пресетов.
import math


def banner(g, x, y, text, color):
    g.text(x, y, text, 72, color, weight=900, anchor='mm',
           stroke_w=10, stroke_color='rgba(0,0,0,0.8)')


def js_round(x):
    """Math.round из JS: половина всегда вверх (Python round() на .5 ловит к чётности)."""
    return math.floor(x + 0.5)


def round_arc(g, cx, cy, r, a0, a1, color, width):
    """Дуга с круглыми концами (canvas lineCap='round'; PIL умеет только плоские)."""
    g.arc(cx, cy, r, a0, a1, color, width)
    for a in (a0, a1):
        g.circle(cx + math.cos(a) * r, cy + math.sin(a) * r, width / 2, fill=color)
