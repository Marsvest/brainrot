# Детерминированный генератор случайных чисел (mulberry32): один и тот же сид — одна и та же симуляция.
# Порция src/engine/rng.js: все операции маскируются до 32 бит, как |0 / >>>0 в JS.
import math
from types import SimpleNamespace

M32 = 0xFFFFFFFF


def mulberry32(a):
    state = a & M32

    def r():
        nonlocal state
        state = (state + 0x6D2B79F5) & M32
        t = state
        # Math.imul: младшие 32 бита произведения
        t = ((t ^ (t >> 15)) * (1 | t)) & M32
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & M32)) & M32) ^ t
        t ^= t >> 14
        return t / 4294967296

    return r


def make_rng(seed):
    r = mulberry32((seed & M32) ^ 0x9E3779B9)

    def rng():
        return r()

    rng.range = lambda a, b: a + (b - a) * r()
    rng.int = lambda a, b: math.floor(a + (b - a + 1) * r())  # Math.floor, не обрезка к нулю
    rng.pick = lambda arr: arr[int(r() * len(arr))]
    rng.sign = lambda: -1 if r() < 0.5 else 1
    return rng
