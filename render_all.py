# Рендер всех доступных пресетов в renders/ с отчётом по времени.
import os
import time

from engine.params import defaults
from engine.render import render_video
from presets import PRESETS

SEED = 42
SECONDS = 10

os.makedirs('renders', exist_ok=True)
rows = []
for p in PRESETS:
    out = os.path.join('renders', f'{p["id"]}.mp4')
    t0 = time.perf_counter()
    render_video(p, defaults(p), seed=SEED, seconds=SECONDS, out=out, quiet=True)
    dt = time.perf_counter() - t0
    size = os.path.getsize(out) / 1e6
    rows.append((p['title'], p['id'], dt, size))
    print(f'{p["id"]}: {dt:.1f} с, {size:.2f} МБ', flush=True)

print()
print(f'{"пресет":<28}{"рендер":>9}{"видео":>8}{"размер":>10}{"скорость":>10}')
for title, pid, dt, size in rows:
    print(f'{title:<28}{dt:>8.1f}с{SECONDS:>7}с{size:>9.2f}МБ{SECONDS / dt:>9.2f}x')
