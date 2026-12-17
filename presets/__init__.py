# Каждый пресет — модуль с одинаковым интерфейсом:
# { id, title, desc, cat, params[], create(params, api) -> Sim(step, render, stats, finished) }
from .spiro import SPIRO
from .plinko import PLINKO
from .dvd import DVD
from .ring_escape import RINGS
from .ball_rings import HERO
from .comet import COMET
from .traps import TRAPS
from .spike_shaft import SHAFT
from .multipliers import MULTI
from .smasher import SMASH
from .lasers import LASERS
from .polygon import POLYGON
from .chain import CHAIN
from .race import RACE
from .paint_war import PAINT
from .neon_draw import NEON
from .pendulum import PENDULUM
from .sand import SAND

# порядок как в src/presets/index.js JS-версии
PRESETS = [RINGS, TRAPS, SHAFT, MULTI, SMASH, COMET, LASERS, HERO,
           PLINKO, POLYGON, CHAIN, RACE, PAINT, NEON, SPIRO, PENDULUM, SAND, DVD]
# категории для пресетов без cat в файле — как в src/presets/index.js
RINGS['cat'] = 'rings'
HERO['cat'] = 'rings'
COMET['cat'] = 'rings'
TRAPS['cat'] = 'multiply'
SHAFT['cat'] = 'multiply'
MULTI['cat'] = 'multiply'
SMASH['cat'] = 'battle'
LASERS['cat'] = 'battle'
CATEGORIES = [
    ['all', 'Все'],
    ['rings', 'Кольца и отскоки'],
    ['multiply', 'Размножение'],
    ['battle', 'Битвы и разрушение'],
    ['art', 'Гипноз и рисование'],
]

def by_id(pid):
    return next((p for p in PRESETS if p['id'] == pid), PRESETS[0])
