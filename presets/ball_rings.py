# Шарик в кольцах (наш): порция src/presets/ballRings.js.
from presets.ring_core import create_ring_sim


def hero_create(p, api):
    return create_ring_sim(p, api, 'character')


HERO = {
    'id': 'hero',
    'title': 'Шарик в кольцах (наш)',
    'desc': 'Шарик-персонаж с гравитацией бьётся о вращающиеся кольца и вылетает через просветы. Каждый удар — нота.',
    'params': [
        {'key': 'rings', 'label': 'Колец', 'type': 'range', 'min': 1, 'max': 30, 'step': 1, 'def': 7, 'rand': [4, 9]},
        {'key': 'outerR', 'label': 'Внешний радиус', 'type': 'range', 'min': 200, 'max': 520, 'step': 1, 'def': 440, 'rand': [360, 500]},
        {'key': 'innerR', 'label': 'Внутренний радиус', 'type': 'range', 'min': 60, 'max': 300, 'step': 1, 'def': 110, 'rand': [80, 150]},
        {'key': 'gap', 'label': 'Размер просвета', 'type': 'range', 'min': 15, 'max': 120, 'step': 1, 'def': 45, 'unit': '°', 'rand': [30, 70]},
        {'key': 'shift', 'label': 'Сдвиг просветов', 'type': 'range', 'min': 0, 'max': 90, 'step': 1, 'def': 25, 'unit': '°'},
        {'key': 'spin', 'label': 'Скорость вращения', 'type': 'range', 'min': 0, 'max': 300, 'step': 1, 'def': 80, 'unit': '°/с', 'rand': [30, 150]},
        {'key': 'alt', 'label': 'Встречное вращение', 'type': 'toggle', 'def': True},
        {'key': 'hue', 'label': 'Оттенок', 'type': 'range', 'min': 0, 'max': 360, 'step': 1, 'def': 280, 'unit': '°'},
        {'key': 'hueRange', 'label': 'Радужность', 'type': 'range', 'min': 0, 'max': 360, 'step': 1, 'def': 300, 'unit': '°'},
        {'key': 'gravity', 'label': 'Гравитация', 'type': 'range', 'min': 0, 'max': 3000, 'step': 10, 'def': 1100, 'rand': [600, 1800]},
        {'key': 'ballR', 'label': 'Размер шарика', 'type': 'range', 'min': 8, 'max': 50, 'step': 1, 'def': 18, 'rand': [12, 24]},
        {'key': 'thick', 'label': 'Толщина колец', 'type': 'range', 'min': 3, 'max': 30, 'step': 1, 'def': 9, 'rand': [5, 16]},
        {'key': 'boost', 'label': 'Ускорение от удара', 'type': 'range', 'min': 0, 'max': 10, 'step': 0.5, 'def': 2, 'unit': '%'},
        {'key': 'bounce', 'label': 'Упругость', 'type': 'range', 'min': 0.8, 'max': 1.1, 'step': 0.01, 'def': 1, 'rand': [0.96, 1.03]},
        {'key': 'ballColor', 'label': 'Цвет шарика', 'type': 'color', 'def': '#ffe14d'},
        {'key': 'trail', 'label': 'Радужный хвост', 'type': 'toggle', 'def': True},
        {'key': 'trailLen', 'label': 'Длина хвоста', 'type': 'range', 'min': 4, 'max': 80, 'step': 1, 'def': 30},
    ],
    'create': hero_create,
}
