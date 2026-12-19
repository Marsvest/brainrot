# Побег из колец: порция src/presets/ringEscape.js.
from presets.ring_core import create_ring_sim


def rings_create(p, api):
    return create_ring_sim(p, api, 'classic')


RINGS = {
    'id': 'rings',
    'title': 'Побег из колец',
    'desc': 'Шарик пробивает кольца по одному, кольцо осыпается.',
    'params': [
        {'key': 'rings', 'label': 'Колец', 'type': 'range', 'min': 2, 'max': 40, 'step': 1, 'def': 12, 'rand': [6, 18]},
        {'key': 'outerR', 'label': 'Внешний радиус', 'type': 'range', 'min': 200, 'max': 520, 'step': 1, 'def': 440, 'rand': [340, 500]},
        {'key': 'gap', 'label': 'Размер прохода', 'type': 'range', 'min': 10, 'max': 120, 'step': 1, 'def': 38, 'unit': '°', 'rand': [24, 70]},
        {'key': 'shift', 'label': 'Сдвиг проходов (спираль)', 'type': 'range', 'min': 0, 'max': 60, 'step': 1, 'def': 12, 'unit': '°'},
        {'key': 'spin', 'label': 'Скорость вращения', 'type': 'range', 'min': 0, 'max': 300, 'step': 1, 'def': 60, 'unit': '°/с', 'rand': [20, 140]},
        {'key': 'alt', 'label': 'Встречное вращение колец', 'type': 'toggle', 'def': False},
        {'key': 'colorIn', 'label': 'Цвет внутри', 'type': 'color', 'def': '#ffd166'},
        {'key': 'colorOut', 'label': 'Цвет снаружи', 'type': 'color', 'def': '#ff3d00'},
        {'key': 'gravity', 'label': 'Гравитация', 'type': 'range', 'min': 0, 'max': 3000, 'step': 10, 'def': 1200, 'rand': [500, 2000]},
        {'key': 'ballR', 'label': 'Размер шарика', 'type': 'range', 'min': 4, 'max': 40, 'step': 1, 'def': 8, 'rand': [6, 12]},
        {'key': 'innerR', 'label': 'Внутренний радиус', 'type': 'range', 'min': 30, 'max': 260, 'step': 1, 'def': 80, 'rand': [50, 130]},
        {'key': 'thick', 'label': 'Толщина колец', 'type': 'range', 'min': 2, 'max': 30, 'step': 1, 'def': 9, 'rand': [4, 14]},
        {'key': 'bounce', 'label': 'Упругость', 'type': 'range', 'min': 0.8, 'max': 1.1, 'step': 0.01, 'def': 1, 'rand': [0.95, 1.04]},
        {'key': 'ballColor', 'label': 'Цвет шарика', 'type': 'color', 'def': '#ffffff'},
        {'key': 'trail', 'label': 'След шарика', 'type': 'toggle', 'def': True},
        {'key': 'trailLen', 'label': 'Длина следа', 'type': 'range', 'min': 4, 'max': 80, 'step': 1, 'def': 24},
    ],
    'create': rings_create,
}
