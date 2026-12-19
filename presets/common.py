# Общие помощники для пресетов.
import math


def banner(g, x, y, text, color):
    g.text(x, y, text, 72, color, weight=900, anchor='mm', family='Unbounded',
           stroke_w=10, stroke_color='rgba(0,0,0,0.8)')


def js_round(x):
    """Math.round из JS: половина всегда вверх (Python round() на .5 ловит к чётности)."""
    return math.floor(x + 0.5)


def round_arc(g, cx, cy, r, a0, a1, color, width, caps=True):
    """Дуга (canvas arc + stroke): caps=True — круглые концы (lineCap='round'), иначе плоские ('butt')."""
    g.arc(cx, cy, r, a0, a1, color, width, caps)
