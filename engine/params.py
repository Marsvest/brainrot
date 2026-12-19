# Работа с параметрами: значения по умолчанию. Порция src/params.js (CLI-части).
def defaults(preset):
    return {p['key']: p['def'] for p in preset['params']}

def clamp(preset, key, v):
    for p in preset['params']:
        if p['key'] == key and p['type'] == 'range':
            return min(p['max'], max(p['min'], v))
    return v
