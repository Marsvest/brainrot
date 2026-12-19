# Стенд сравнения Python-порта с JS-оригиналом: покадровая доля пикселей, расходящихся больше
# чем на 24/255 в любом канале. Сид 42, 10 с (300 кадров по 30 fps), пресет по умолчанию.
#
#   python compare/compare.py                     # все пресеты, сырые кадры
#   python compare/compare.py smasher neon        # выбранные пресеты
#   python compare/compare.py smasher --mp4       # дополнительно кадры из готового MP4
#   python compare/compare.py smasher --dump 3    # сохранить JS/Python/diff худших кадров
#
# JS-версия (ветка main) гоняется в headless Edge/Chrome: страница harness.html рендерит кадры
# и отдаёт PNG локальному серверу. Зависимостей нет; JS-исходники выгружаются из git сами.
import os
import sys
import subprocess
import tempfile
import shutil
import threading
import http.server
import urllib.parse
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
TMP = os.environ.get('BRAINROT_COMPARE_TMP') or r'C:\Temp\opencode\brainrot-compare'
W, H, TH = 1080, 1920, 24          # порог расхождения в уровне канала
JS = os.path.join(HERE, 'js')
BROWSERS = [
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
]
FONTS = {'/fonts/inter.ttf': 'Inter[opsz,wght].ttf', '/fonts/unbounded.ttf': 'Unbounded[wght].ttf'}


def export_js():
    """src/ + index.html ветки main → compare/js/ (стенду нужны ES-модули оригинала)."""
    if os.path.exists(os.path.join(JS, 'src', 'presets', 'index.js')):
        return
    files = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'main', '--', 'src', 'index.html'],
                           capture_output=True, text=True, cwd=ROOT).stdout.split()
    for f in files:
        dst = os.path.join(JS, f)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, 'wb') as fh:
            fh.write(subprocess.run(['git', 'show', 'main:' + f], capture_output=True, cwd=ROOT).stdout)


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(('127.0.0.1', 0), Handler)
        self.done = threading.Event()
        self.error = None
        self.out = None
        threading.Thread(target=self.serve_forever, daemon=True).start()

    @property
    def url(self):
        return 'http://127.0.0.1:%d' % self.server_address[1]


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _file(self, path, ctype):
        try:
            with open(path, 'rb') as f:
                data = f.read()
        except OSError:
            return self._send(404, b'not found')
        self._send(200, data, ctype)

    def _send(self, code, data, ctype='text/plain'):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == '/harness.html':
            return self._file(os.path.join(HERE, 'harness.html'), 'text/html; charset=utf-8')
        if path in FONTS:
            return self._file(os.path.join(ROOT, 'fonts', FONTS[path]), 'font/ttf')
        rel = path[len('/js/'):]
        if path.startswith('/js/') and '..' not in rel:
            ctype = {'.js': 'text/javascript', '.css': 'text/css'}.get(os.path.splitext(path)[1], 'text/plain')
            return self._file(os.path.join(JS, rel), ctype + '; charset=utf-8')
        self._send(404, b'not found')

    def do_POST(self):
        data = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        u = urllib.parse.urlparse(self.path)
        if u.path == '/frame':
            i = int(urllib.parse.parse_qs(u.query)['i'][0])
            with open(os.path.join(self.server.out, '%04d.png' % i), 'wb') as f:
                f.write(data)
            return self._send(200, b'ok')
        if u.path == '/fail':
            self.server.error = data.decode('utf-8', 'replace')
        self.server.done.set()
        self._send(200, b'ok')


def capture_js(preset, n, seed, fps, glow, bg, server, timeout=600):
    """Кадры JS-версии → TMP/js/<пресет>-.../0000.png… (кэш: захват повторно не запускается)."""
    out = os.path.join(TMP, 'js', '%s-s%d-f%d-n%d-g%s-%s' % (preset['id'], seed, fps, n, glow, bg))
    if all(os.path.exists(os.path.join(out, '%04d.png' % i)) for i in range(n)):
        return out
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    server.out, server.error = out, None
    server.done.clear()
    browser = next((b for b in BROWSERS if os.path.exists(b)), None)
    if not browser:
        sys.exit('Не найден Edge/Chrome для захвата JS-версии.')
    profile = tempfile.mkdtemp(prefix='profile', dir=TMP)
    q = urllib.parse.urlencode(dict(preset=preset['id'], seed=seed, fps=fps, frames=n, w=W, h=H, glow=glow, bg=bg))
    proc = subprocess.Popen(
        [browser, '--headless=new', '--user-data-dir=' + profile, '--no-first-run', '--disable-extensions',
         '--mute-audio', '--hide-scrollbars', '--window-size=%d,%d' % (W, H), server.url + '/harness.html?' + q],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not server.done.wait(timeout):
            sys.exit('Браузер не ответил за %d с (пресет %s).' % (timeout, preset['id']))
        if server.error:
            sys.exit('Ошибка в JS-версии (%s):\n%s' % (preset['id'], server.error))
        missing = [i for i in range(n) if not os.path.exists(os.path.join(out, '%04d.png' % i))]
        if missing:
            sys.exit('Браузер отдал не все кадры %s: нет %d из %d.' % (preset['id'], len(missing), n))
    finally:
        if os.name == 'nt':
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
        else:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)
    return out


def _pct(a, b):
    import numpy as np
    return float((np.abs(a.astype(np.int16) - b) > TH).any(axis=2).mean() * 100)


def _load(path):
    import numpy as np
    from PIL import Image
    return np.asarray(Image.open(path).convert('RGB'))


def make_stage(preset, seed, ss):
    from engine.stage import Stage
    from engine.params import defaults
    stage = Stage(ss=ss)
    stage.load(preset, defaults(preset), seed)
    return stage


def _skip(stage):
    """Кадр без рисования: тряска в render_frame расходует свой rng на каждом кадре с тряской —
    при пропуске кадра расходуем так же, иначе сдвиг на кадрах с тряской не совпадёт с последовательным рендером."""
    if stage.shake_amt > 0.3:
        stage._jitter(); stage._jitter()


def _measure(job):
    """Кадры [lo, hi) одного пресета: домотать симуляцию до lo (без рисования), дальше кадр за кадром."""
    pid, seed, fps, ss, lo, hi, js_dir = job
    from presets import by_id
    stage = make_stage(by_id(pid), seed, ss)
    res = []
    for i in range(hi):
        stage.update(1 / fps)
        if i >= lo:
            res.append(_pct(_py_frame(stage), _load(os.path.join(js_dir, '%04d.png' % i))))
        else:
            _skip(stage)
    return res


def _py_frame(stage):
    import numpy as np
    return np.asarray(stage.render_frame().convert('RGB'))


def measure_raw(preset, seed, fps, n, ss, js_dir, procs):
    chunk = max(1, -(-n // procs))
    jobs = [(preset['id'], seed, fps, ss, lo, min(n, lo + chunk), js_dir) for lo in range(0, n, chunk)]
    with Pool(min(procs, len(jobs))) as pool:
        return [p for part in pool.map(_measure, jobs) for p in part]


def measure_mp4(preset, seed, fps, n, ss, js_dir):
    """Кадры из готового MP4 (как их видит зритель) против JS."""
    import numpy as np
    from engine.render import render_video
    out = os.path.join(TMP, 'mp4', '%s-s%d-ss%d.mp4' % (preset['id'], seed, ss))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    render_video(preset, __import__('engine.params', fromlist=['defaults']).defaults(preset), seed,
                 seconds=n / fps, fps=fps, res=(W, H), ss=ss, sound=False, out=out, quiet=True)
    raw = subprocess.run([shutil.which('ffmpeg'), '-v', 'error', '-i', out, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    return [_pct(frames[i], _load(os.path.join(js_dir, '%04d.png' % i))) for i in range(len(frames))]


def dump(preset, seed, fps, n, ss, js_dir, per_frame, k, out_dir):
    """Худшие k кадров: тепловая карта расхождения + крупные фрагменты самых расходящихся зон."""
    import numpy as np
    from PIL import Image
    os.makedirs(out_dir, exist_ok=True)
    for i in sorted(sorted(range(len(per_frame)), key=lambda j: -per_frame[j])[:k]):
        py = _py_frame_after(preset, seed, fps, ss, i)
        js = _load(os.path.join(js_dir, '%04d.png' % i))
        d = np.abs(py.astype(np.int16) - js).max(axis=2)
        heat = np.zeros((H, W, 3), np.uint8)
        heat[..., 0] = np.clip(d * 8, 0, 255)
        Image.fromarray(heat).resize((W // 4, H // 4)).save(os.path.join(out_dir, '%04d_heat.png' % i))
        # 3 самых плотных блока 120×120 → фрагменты 360×360 (JS | Python | diff×4), ×2
        B, S = 120, 360
        dens = (d > TH).reshape(H // B, B, W // B, B).mean(axis=(1, 3)).ravel()
        tiles = []
        for top in np.argsort(dens)[::-1][:3]:
            if dens[top] <= 0:
                break
            y0, x0 = divmod(int(top), W // B)
            bx, by = max(0, min(W - S, x0 * B + B // 2 - S // 2)), max(0, min(H - S, y0 * B + B // 2 - S // 2))
            box = (bx, by, bx + S, by + S)
            row = Image.new('RGB', (S * 3 + 20, S), (40, 40, 40))
            row.paste(Image.fromarray(js).crop(box), (0, 0))
            row.paste(Image.fromarray(py).crop(box), (S + 10, 0))
            dd = Image.fromarray(np.clip(d * 4, 0, 255).astype(np.uint8)).convert('RGB')
            row.paste(dd.crop(box), (S * 2 + 20, 0))
            tiles.append(row.resize((row.width * 2, S * 2), Image.NEAREST))
        if tiles:
            sheet = Image.new('RGB', (tiles[0].width, S * 2 * len(tiles)))
            for t, tile in enumerate(tiles):
                sheet.paste(tile, (0, S * 2 * t))
            sheet.save(os.path.join(out_dir, '%04d_tiles.png' % i))
    return out_dir


def _py_frame_after(preset, seed, fps, ss, i):
    stage = make_stage(preset, seed, ss)
    for _ in range(i):
        stage.update(1 / fps)
        _skip(stage)
    stage.update(1 / fps)
    return _py_frame(stage)


def main(argv=None):
    import numpy as np
    argv = sys.argv[1:] if argv is None else argv
    ids, opts = [], {}
    it = iter(argv)
    for a in it:
        if a.startswith('--'):
            opts[a[2:]] = next(it) if a in ('--ss', '--seed', '--fps', '--frames', '--dump', '--jobs') else True
        else:
            ids.append(a)
    n, fps, ss, seed, k = int(opts.get('frames', 300)), int(opts.get('fps', 30)), int(opts.get('ss', 2)), int(opts.get('seed', 42)), int(opts.get('dump', 0))
    from presets import PRESETS, by_id
    sel = [by_id(i) for i in ids] or PRESETS
    os.makedirs(TMP, exist_ok=True)
    export_js()
    server = Server()
    procs = max(1, int(opts.get('jobs', 6)))   # оставляет ядра браузеру и системе; --jobs больше/меньше
    rows = []
    for preset in sel:
        js_dir = capture_js(preset, n, seed, fps, 0.55, 'black', server)
        raw = measure_raw(preset, seed, fps, n, ss, js_dir, procs)
        mp4 = measure_mp4(preset, seed, fps, n, ss, js_dir) if opts.get('mp4') else None
        if k:
            dump(preset, seed, fps, n, ss, js_dir, raw, k, os.path.join(TMP, 'diff', preset['id']))
        rows.append((preset['title'], np.mean(raw), np.max(raw), mp4 and np.mean(mp4), mp4 and np.max(mp4), int(np.argmax(raw))))
        t, mr, xr, mm, xm, worst = rows[-1]
        print('%-20s raw %5.2f / %5.2f%s   worst frame %d' % (t, mr, xr, ('   mp4 %5.2f / %5.2f' % (mm, xm)) if mp4 else '', worst), flush=True)
    print('avg raw %5.2f / %5.2f' % (np.mean([r[1] for r in rows]), np.max([r[2] for r in rows])))
    server.shutdown()


if __name__ == '__main__':
    main()
