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
# JS-вектор mulberry32(0): первое значение ≈ 0.98196328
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
