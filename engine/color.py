# Цвета: порция src/engine/color.js. Функции возвращают те же строки ('#rrggbb', 'hsla(...)'),
# чтобы код пресетов совпадал с JS один в один; разбор строк делает engine.canvas.parse_color.
import math

def hex_to_rgb(h):
    h = str(h).replace('#', '')
    if len(h) == 3:
        h = ''.join(c + c for c in h)
    n = int(h, 16) if h else 0
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255]

def rgb_to_hex(r, g, b):
    cl = lambda v: max(0, min(255, round(v)))
    return '#%02x%02x%02x' % (cl(r), cl(g), cl(b))

def mix(a, b, t):
    A, B = hex_to_rgb(a), hex_to_rgb(b)
    return rgb_to_hex(A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t, A[2] + (B[2] - A[2]) * t)

def hsl_to_hex(h, s, l):
    s /= 100; l /= 100
    k = lambda n: (n + h / 30) % 12
    a = s * min(l, 1 - l)
    f = lambda n: l - a * max(-1, min(k(n) - 3, min(9 - k(n), 1)))
    return rgb_to_hex(255 * f(0), 255 * f(8), 255 * f(4))

GRADIENTS = {
    'fire': ['#2a0000', '#ff2200', '#ff8800', '#ffee55', '#ffffff'],
    'ocean': ['#001a4d', '#0066ff', '#00d4ff', '#a8fff3', '#ffffff'],
    'neon': ['#ff00e6', '#7a2bff', '#00f0ff', '#39ff14', '#fff200', '#ff00e6'],
    'candy': ['#ff7eb6', '#ffd1e8', '#a0e7ff', '#c3b1ff', '#ff7eb6'],
    'toxic': ['#0b3d00', '#39ff14', '#d4ff00', '#ffffff', '#39ff14'],
}

def palette(name, t):
    """Цвет из палитры по t ∈ [0,1)."""
    t = (t % 1 + 1) % 1
    if name == 'rainbow':
        return hsl_to_hex(t * 360, 92, 58)
    if name == 'pastel':
        return hsl_to_hex(t * 360, 75, 78)
    g = GRADIENTS.get(name, GRADIENTS['neon'])
    x = t * (len(g) - 1)
    i = int(x)
    return mix(g[i], g[min(len(g) - 1, i + 1)], x - i)

PALETTE_OPTIONS = [
    ['rainbow', 'Радуга'], ['neon', 'Неон'], ['pastel', 'Пастель'], ['fire', 'Огонь'],
    ['ocean', 'Океан'], ['candy', 'Конфетки'], ['toxic', 'Токсик'],
]

def hsl_rgb(h, s, l):
    """hsl → (r,g,b) 0..255 — для разбора строк 'hsla(...)'."""
    s /= 100; l /= 100
    k = lambda n: (n + h / 30) % 12
    a = s * min(l, 1 - l)
    f = lambda n: l - a * max(-1, min(k(n) - 3, min(9 - k(n), 1)))
    return (round(255 * f(0)), round(255 * f(8)), round(255 * f(4)))
