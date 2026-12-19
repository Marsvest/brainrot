# Самопроверка: детерминизм, рендер всех пресетов среза, звук, полный пайплайн.
# Запуск: python test_smoke.py
import os
import numpy as np

from engine.rng import make_rng, mulberry32
from engine.params import defaults
from engine.audio import Sound, write_wav
from engine.stage import Stage, STEP
from engine.render import render_video
from presets import PRESETS, by_id

fails = []

def check(name, cond):
    print(('OK  ' if cond else 'FAIL') + ' ' + name)
    if not cond:
        fails.append(name)

# --- rng: один сид — одна последовательность
r1, r2 = make_rng(42), make_rng(42)
check('rng: последовательности совпадают', [r1() for _ in range(100)] == [r2() for _ in range(100)])
r3 = make_rng(7)
vals = [r3() for _ in range(1000)]
check('rng: значения в [0,1)', all(0 <= v < 1 for v in vals))
check('rng: range в границах', all(5 <= r3.range(5, 10) <= 10 for _ in range(100)))
check('rng: int целые в границах', all(3 <= (v := r3.int(3, 4)) <= 4 for _ in range(50)))
# Math.floor, а не обрезка к нулю: при r() < 1/7 значение < -2, floor даёт -3; обрезка никогда бы не дала -3
r4 = make_rng(7)
check('rng: int(-3, 3) — нижняя граница достижима', [r4.int(-3, 3) for _ in range(500)].count(-3) > 30)
# Эталон — реальный JS (проверено node): mulberry32(0) и mulberry32(42)
check('rng: известный вектор mulberry32(0)', abs(mulberry32(0)() - 0.26642920868471265) < 1e-12)
check('rng: известный вектор mulberry32(42)', abs(mulberry32(42)() - 0.6011037519201636) < 1e-12)

# --- физика: отражение от стенки
from engine.physics import collide_circle_point
b = {'x': 10, 'y': 0, 'vx': 100, 'vy': 0, 'r': 10}
imp = collide_circle_point(b, 15, 0, 5)  # круг справа, шарик врезался
check('физика: удар выталкивает и разворачивает vx', imp > 0 and b['vx'] < 0 and b['x'] <= 0)

# --- рендер каждого пресета среза: кадр не пустой и детерминированный
for preset in PRESETS:
    st1 = Stage(ss=1)
    st1.settings['glow'] = 0.55
    st1.load(preset, defaults(preset), 123)
    for _ in range(round(1.0 / STEP)):
        st1.update(1 / 120)
    f1 = np.asarray(st1.render_frame())
    st2 = Stage(ss=1)
    st2.settings['glow'] = 0.55
    st2.load(preset, defaults(preset), 123)
    for _ in range(round(1.0 / STEP)):
        st2.update(1 / 120)
    f2 = np.asarray(st2.render_frame())
    check(f'{preset["id"]}: кадр рендерится', f1.shape == (1920, 1080, 3) and f1.var() > 1)
    check(f'{preset["id"]}: кадры детерминированы', np.array_equal(f1, f2))

# --- звук: события plinko дают ненулевую дорожку в пределах [-1,1]
snd = Sound(seed=5)
st = Stage(audio=snd, ss=1)
st.load(by_id('plinko'), {**defaults(by_id('plinko')), 'every': 0.05}, 5)
for _ in range(round(2.0 / STEP)):
    st.update(1 / 120)
check('звук: события собираются', len(snd.events) > 0)
track = snd.render(2.0)
check('звук: дорожка ненулевая и без клиппинга', float(np.abs(track).max()) > 0.01 and float(np.abs(track).max()) <= 1.0)
write_wav('_test.wav', track)
check('звук: wav пишется', os.path.getsize('_test.wav') > 1000)
os.remove('_test.wav')

# --- sort() V8 (гонка): порядок и число вызовов компаратора — эталоны сняты в node, v8 13.6
from presets.common import v8_sort
for n, seed, want, calls in [(2, 1, [0, 1], 1), (3, 1, [0, 1, 2], 3), (3, 2, [0, 2, 1], 4), (3, 3, [2, 0, 1], 4),
                             (8, 1, [7, 6, 0, 1, 4, 2, 5, 3], 16), (8, 2, [0, 6, 4, 5, 2, 7, 1, 3], 17),
                             (12, 1, [9, 7, 8, 6, 0, 11, 1, 4, 2, 5, 10, 3], 30), (12, 3, [4, 2, 0, 5, 8, 3, 7, 6, 11, 10, 9, 1], 30)]:
    r, used = mulberry32(seed), []
    got = v8_sort(range(n), lambda: (used.append(1), r())[1])
    check(f'v8 sort n={n} seed={seed}: порядок и расход rng', got == want and len(used) == calls)

# --- точное покрытие фигур (engine/raster): против плотной выборки 150×150 на пиксель
import engine.raster as raster
_t = (np.arange(150) + 0.5) / 150
def _ref(ind, x0, y0, cols, rows):
    xs = x0 + np.arange(cols)[None, None, :, None] + _t[None, None, None, :]
    ys = y0 + np.arange(rows)[:, None, None, None] + _t[None, :, None, None]
    return ind(xs, ys).reshape(rows, 150, cols, 150).mean(axis=(1, 3))
def _cov_err(tile, ind):
    y, x, cov = tile
    return float(np.abs(cov - _ref(ind, x, y, cov.shape[1], cov.shape[0])).max())
cx, cy, r = 4.3, 5.6, 2.7
check('raster: круг — точная площадь', _cov_err(raster.disc(cx, cy, r), lambda X, Y: np.hypot(X - cx, Y - cy) <= r) < 0.008)
x1, y1, x2, y2, h = 2.2, 7.1, 8.4, 3.3, 1.1
def _seg_dist(X, Y):
    dx, dy = x2 - x1, y2 - y1
    q = np.clip(((X - x1) * dx + (Y - y1) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(X - x1 - q * dx, Y - y1 - q * dy)
check('raster: линия с круглыми концами', _cov_err(raster.capsule(x1, y1, x2, y2, h), lambda X, Y: _seg_dist(X, Y) <= h) < 0.008)
a0, a1, half = 0.4, 2.3, 0.4
def _arc_dist(X, Y):  # до дуги: по радиусу внутри диапазона углов, иначе до ближайшего конца
    on = (np.arctan2(Y - cy, X - cx) - a0) % (2 * np.pi) <= a1 - a0
    ends = np.minimum(np.hypot(X - (cx + r * np.cos(a0)), Y - (cy + r * np.sin(a0))),
                      np.hypot(X - (cx + r * np.cos(a1)), Y - (cy + r * np.sin(a1))))
    return np.where(on, np.abs(np.hypot(X - cx, Y - cy) - r), ends)
check('raster: дуга с круглыми концами', _cov_err(raster.arc(cx, cy, r, half, a0, a1), lambda X, Y: _arc_dist(X, Y) <= half) < 0.008)

# --- canvas: премультиплицированный Board и наложение G — векторы по формулам canvas
# (см. комментарии в canvas.py: 'lighter' складывает premul-цвет и альфу, fade = round(v·(255−a8)/255),
#  erase = destination-out; значения фиксируют формулы, чтобы регресс ловился без прогона сравнения с JS)
from engine.canvas import Board, G
b = Board(6, 4, 1)
b.line(0.5, 2, 5.5, 2, '#ff0000', 1)
row = np.asarray(b.im)[2]
check('canvas: Board.line — premul-вставка (половинное покрытие)', row[2].tolist() == [128, 0, 0, 128] and row[0].tolist() == [114, 0, 0, 114])
b.fade(0.5)
row = np.asarray(b.im)[2]
check('canvas: Board.fade — rgb и альфа по формуле браузера', row[2].tolist() == [64, 0, 0, 192] and row[0].tolist() == [57, 0, 0, 185])
b.erase(3, 2, 1.0)
row = np.asarray(b.im)[2]
check('canvas: Board.erase — destination-out', row[2].tolist() == [14, 0, 0, 41] and row[0].tolist() == [57, 0, 0, 185])
g = G(6, 4, 1)
g.circle(3, 2, 1.5, fill='rgba(255,128,0,0.5)')
check('canvas: G.circle — source-over с альфой', np.asarray(g.im)[2][3].tolist() == [128, 64, 0])
g.lighter(True)
g.circle(3, 2, 1.5, fill='#00ff00')
check('canvas: G.lighter — сложение с насыщением', np.asarray(g.im)[2][3].tolist() == [128, 255, 0])

# --- полный пайплайн: короткий ролик через ffmpeg
out = render_video(by_id('dvd'), defaults(by_id('dvd')), 1, seconds=0.6, fps=30,
                   res=(360, 640), ss=1, out='_test.mp4', quiet=True)
check('пайплайн: mp4 создан', os.path.exists(out) and os.path.getsize(out) > 1000)
os.remove(out)

print()
if fails:
    print('ПРОВАЛЕНО:', ', '.join(fails))
    raise SystemExit(1)
print('Все проверки пройдены.')
