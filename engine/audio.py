# Синтезированный звук: порция src/engine/audio.js.
# В браузере WebAudio играет в реальном времени; здесь события play() собираются
# с временем симуляции, а дорожка синтезируется в numpy и подмешивается ffmpeg'ом.
import math
import numpy as np
from .rng import make_rng

PENTA = [0, 2, 4, 7, 9]
GAPS = {'bounce': 0.035, 'note': 0.05, 'pop': 0.03, 'tick': 0.025, 'laser': 0.07,
        'shatter': 0.09, 'boom': 0.15, 'thud': 0.06, 'clone': 0.05, 'exit': 0.06}

class Sound:
    def __init__(self, seed=1, sample_rate=44100, volume=0.6):
        self.sr = sample_rate
        self.volume = volume
        self.events = []          # (t, name, opts)
        self.last = {}
        # шум и случайные смещения — отдельный сид, чтобы не влиять на симуляцию
        self.rng = make_rng((seed ^ 0xA5A5A5A5) & 0xFFFFFFFF)
        n = sample_rate
        self.noise_buf = np.array([self.rng() * 2 - 1 for _ in range(n)])

    def play(self, name, o=None, t=0.0):
        o = o or {}
        gap = GAPS.get(name, 0.04)
        if name in self.last and t - self.last[name] < gap:
            return
        self.last[name] = t
        self.events.append((t, name, o))

    # ---- синтез ----
    def _tone(self, buf, t0, freq, dur, wtype='sine', vol=0.3, slide=None):
        sr = self.sr
        n0 = max(0, int(t0 * sr))
        n = int((dur + 0.02) * sr)
        if n0 >= len(buf):
            return
        idx = np.arange(min(n, len(buf) - n0))
        u = idx / sr
        f = freq * (slide / freq) ** np.minimum(u / dur, 1.0) if slide else np.full(len(idx), freq)
        ph = 2 * math.pi * np.cumsum(f) / sr
        if wtype == 'sine':
            w = np.sin(ph)
        elif wtype == 'square':
            w = np.sign(np.sin(ph))
        elif wtype == 'triangle':
            w = 2 / math.pi * np.arcsin(np.sin(ph))
        else:  # sawtooth
            w = 2 * ((f * u) % 1) - 1
        env = np.where(
            u < 0.006,
            1e-4 * (vol / 1e-4) ** np.minimum(np.maximum(u, 0) / 0.006, 1.0),
            vol * (1e-4 / vol) ** ((u - 0.006) / (dur - 0.006)),
        )
        buf[n0:n0 + len(idx)] += w * env * self.volume

    def _noise(self, buf, t0, dur, freq=2000, vol=0.3, q=0.8):
        sr = self.sr
        n0 = max(0, int(t0 * sr))
        n = int((dur + 0.02) * sr)
        if n0 >= len(buf):
            return
        off = int(self.rng() * 0.5 * sr)
        seg = np.empty(n)
        m = min(n, len(self.noise_buf) - off)
        seg[:m] = self.noise_buf[off:off + m]
        if m < n:
            seg[m:] = self.noise_buf[:n - m]
        u = np.arange(n) / sr
        env = vol * (1e-4 / vol) ** np.minimum(u / dur, 1.0)
        buf[n0:n0 + n] += _bandpass(seg, freq, q, sr) * env * self.volume

    def _note(self, buf, t0, i, vol=0.25, dur=0.4):
        deg = PENTA[((i % 5) + 5) % 5] + 12 * ((i // 5) % 3)
        f = 261.63 * 2 ** (deg / 12)
        self._tone(buf, t0, f, dur, 'triangle', vol)
        self._tone(buf, t0, f * 2, dur * 0.6, 'sine', vol * 0.35)

    def render(self, duration):
        """Вся дорожка: события → сэмплы (float, -1..1)."""
        # +0.75с — хвост самого длинного звука (boom 0.7с+0.02), чтобы события
        # у конца видео не обрезались по буферу
        buf = np.zeros(int((duration + 0.75) * self.sr), dtype=np.float64)
        for t, name, o in self.events:
            v = max(0.15, min(1, o.get('v', 0.7)))
            i = o.get('i', 0)
            if name == 'bounce':
                self._tone(buf, t, 160 + 260 * v + i * 6, 0.14, 'sine', 0.45 * v, slide=70)
            elif name == 'note':
                self._note(buf, t, i, 0.28 * v)
            elif name == 'pop':
                self._tone(buf, t, 500 + self.rng() * 700, 0.07, 'sine', 0.18 * v, slide=1400)
            elif name == 'tick':
                self._tone(buf, t, 900 + i * 70, 0.05, 'square', 0.06 * v, slide=400)
            elif name == 'clone':
                self._note(buf, t, i, 0.16, 0.18)
            elif name == 'exit':
                self._tone(buf, t, 660, 0.12, 'triangle', 0.22, slide=990)
            elif name == 'laser':
                self._tone(buf, t, 1600 + self.rng() * 600, 0.06, 'sawtooth', 0.025, slide=500)
            elif name == 'thud':
                self._tone(buf, t, 140, 0.2, 'sine', 0.6 * v, slide=50)
                self._noise(buf, t, 0.1, 800, 0.2)
            elif name == 'shatter':
                self._noise(buf, t, 0.4, 2600, 0.45 * v, 0.6)
                self._tone(buf, t, 110, 0.3, 'sine', 0.4 * v, slide=40)
            elif name == 'boom':
                self._noise(buf, t, 0.7, 500, 0.8, 0.5)
                self._tone(buf, t, 70, 0.6, 'sine', 0.8, slide=30)
        n = int(duration * self.sr)
        buf = buf[:n]
        # shortcut: компрессор WebAudio не эмулируется, только защита от клиппинга; апгрейд при искажениях
        peak = np.abs(buf).max()
        if peak > 0.97:
            buf *= 0.97 / peak
        return buf

def _bandpass(x, f0, q, sr):
    """RBJ biquad bandpass, константная добротность."""
    w = 2 * math.pi * f0 / sr
    alpha = math.sin(w) / (2 * q)
    cw = math.cos(w)
    a0 = 1 + alpha
    b0 = alpha / a0; b2 = -alpha / a0
    a1 = -2 * cw / a0; a2 = (1 - alpha) / a0
    y = np.empty_like(x)
    x1 = x2 = y1 = y2 = 0.0
    for i in range(len(x)):
        xi = x[i]
        yi = b0 * xi + b2 * x2 - a1 * y1 - a2 * y2
        x2 = x1; x1 = xi
        y2 = y1; y1 = yi
        y[i] = yi
    return y

def write_wav(path, samples, sr=44100):
    import wave
    # TPDF-подобный dither ±1 LSB: у сборки ffmpeg на этой машине AAC-энкодер
    # затыкается на длинных сериях точных нулей (тишина до первого события),
    # dither стандартно лечит это и на слух неощутим. Сид фиксирован — детерминизм.
    rng = np.random.default_rng(0x5EED)
    vals = samples * 32767 + rng.integers(-1, 2, len(samples))
    data = np.clip(np.rint(vals), -32768, 32767).astype('<i2').tobytes()
    with wave.open(path, 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(data)
