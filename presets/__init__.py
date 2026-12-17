# Каждый пресет — модуль с одинаковым интерфейсом:
# { id, title, desc, cat, params[], create(params, api) -> Sim(step, render, stats, finished) }
from .spiro import SPIRO
from .plinko import PLINKO
from .dvd import DVD
from .ring_escape import RINGS
from .ball_rings import HERO

PRESETS = [SPIRO, PLINKO, DVD, RINGS, HERO]
# категории для пресетов без cat в файле — как в src/presets/index.js
RINGS['cat'] = 'rings'
HERO['cat'] = 'rings'
CATEGORIES = [
    ['all', 'Все'],
    ['rings', 'Кольца и отскоки'],
    ['multiply', 'Размножение'],
    ['battle', 'Битвы и разрушение'],
    ['art', 'Гипноз и рисование'],
]

def by_id(pid):
    return next((p for p in PRESETS if p['id'] == pid), PRESETS[0])
