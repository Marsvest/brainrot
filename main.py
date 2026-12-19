# CLI: python main.py <пресет> [флаги] → MP4 1080×1920 со звуком.
import argparse
import sys

from engine.params import defaults, clamp
from engine.render import render_video
from presets import PRESETS, by_id

def add_param_flags(ap, preset):
    for p in preset['params']:
        key = p['key']
        t = p['type']
        try:
            if t == 'range':
                typ = int if (p.get('step') or 1) >= 1 else float
                ap.add_argument(f'--{key}', type=typ, default=p['def'],
                                help=f'{p["label"]} ({p["min"]}–{p["max"]})')
            elif t == 'toggle':
                ap.add_argument(f'--{key}', action='store_true', default=None, help=f'{p["label"]} (вкл)')
                ap.add_argument(f'--no-{key}', dest=key, action='store_false', help=f'{p["label"]} (выкл)')
            elif t == 'select':
                ap.add_argument(f'--{key}', choices=[v for v, _ in p['options']], default=p['def'],
                                help=f'{p["label"]}: {", ".join(v for v, _ in p["options"])}')
            else:  # color / text
                ap.add_argument(f'--{key}', type=str, default=p['def'], help=f'{p["label"]}')
        except argparse.ArgumentError:
            # collision with a service flag — the parameter remains with the default value (as in the web version)
            print(f'warning: flag --{key} of preset "{preset["id"]}" conflicts with a service flag', file=sys.stderr)

def build_parser(preset=None):
    ap = argparse.ArgumentParser(
        prog='zalipalka',
        description='Генератор залипалок: офлайн-рендер satisfying-видео со звуком (порт веб-версии на Python+PIL).')
    ap.add_argument('preset', choices=[p['id'] for p in PRESETS], help='пресет')
    ap.add_argument('--seed', type=int, default=1, help='сид генератора (одинаковый сид = одинаковое видео)')
    ap.add_argument('--seconds', type=float, default=10, help='длительность, с')
    ap.add_argument('--fps', type=int, default=30, help='частота кадров')
    ap.add_argument('--res', default='1080x1920', help='разрешение WxH')
    ap.add_argument('--ss', type=int, default=2, help='суперсэмплинг (антиалиасинг): 1 — быстро, 2/3 — качественно')
    ap.add_argument('--crop', dest='area', choices=['full', 'square', 'half'], default='full', help='область кадра')
    ap.add_argument('--glow', type=float, default=0.55, help='сила свечения (bloom)')
    ap.add_argument('--bg', choices=['black', 'violet', 'space', 'grid'], default='black', help='фон')
    ap.add_argument('--title', default='', help='заголовок поверх видео')
    ap.add_argument('--counters', action='store_true', help='показывать счётчики пресета')
    ap.add_argument('--sim', dest='speed', type=float, default=1, help='множитель скорости симуляции')
    ap.add_argument('--no-sound', dest='sound', action='store_false', help='без звука')
    ap.add_argument('--out', default='', help='файл результата (по умолчанию zalip_<пресет>_<сид>.mp4)')
    if preset:
        add_param_flags(ap, preset)
    return ap

def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    # при перенаправлении вывода (в файл, пайп) кодировка консоли может не содержать «×» — не падать на печати
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(errors='replace')
    # флаги пресета зависят от пресета: сначала узнаём пресет, потом строим полный парсер
    ap0 = argparse.ArgumentParser(add_help=False)
    ap0.add_argument('preset', nargs='?', choices=[p['id'] for p in PRESETS], default='plinko')
    ns0, _ = ap0.parse_known_args(argv)
    preset = by_id(ns0.preset)
    ns = build_parser(preset).parse_args(argv)

    params = defaults(preset)
    for p in preset['params']:
        v = getattr(ns, p['key'])
        if v is not None and v != p['def']:
            params[p['key']] = clamp(preset, p['key'], v) if p['type'] == 'range' else v
    try:
        w, h = (int(x) for x in ns.res.lower().split('x'))
        if w <= 0 or h <= 0:
            raise ValueError
    except ValueError:
        raise SystemExit(f'--res: ожидалось разрешение WxH (например 1080x1920), получено {ns.res!r}')
    out = ns.out or f'zalip_{ns.preset}_{ns.seed}.mp4'
    render_video(preset, params, ns.seed, seconds=ns.seconds, fps=ns.fps, res=(w, h),
                 ss=ns.ss, area=ns.area, glow=ns.glow, bg=ns.bg, title=ns.title,
                 counters=ns.counters, speed=ns.speed, sound=ns.sound, out=out)

if __name__ == '__main__':
    main()
