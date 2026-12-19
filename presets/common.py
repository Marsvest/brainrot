# Общие помощники для пресетов.
import math


def banner(g, x, y, text, color):
    g.text(x, y, text, 72, color, weight=900, anchor='mm', family='Unbounded',
           stroke_w=10, stroke_color='rgba(0,0,0,0.8)')


def js_round(x):
    """Math.round из JS: половина всегда вверх (Python round() на .5 ловит к чётности)."""
    return math.floor(x + 0.5)


def v8_sort(items, rng):
    """Array.prototype.sort с компаратором rng() − 0.5 — как в V8 (для «Гонки шариков»: порядок цветов на старте).
    Результат зависит от того, в каком порядке алгоритм вызывает компаратор, поэтому воспроизведён дословно
    путь V8 для массивов короче 64 (third_party/v8/builtins/array-sort.tq): естественный прогон CountAndMakeRun,
    затем BinaryInsertionSort до конца. Эталон — трассы node (v8 13.6), см. test_smoke.py."""
    a = list(items)
    n = len(a)
    if n < 2:
        return a

    def less(x, y):  # Compare(x, y) < 0
        return rng() < 0.5

    # прогон с начала: a[0] <= a[1] <= … либо строго убывающий (развёртывается на месте)
    run = 2
    descending = less(a[1], a[0])
    prev = a[1]
    for i in range(2, n):
        cur = a[i]
        if less(cur, prev) != descending:
            break
        prev = cur
        run += 1
    if descending:
        a[:run] = a[:run][::-1]
    # [0, run) уже отсортирован: каждый следующий — бинарным поиском места (устойчиво)
    for start in range(run, n):
        left, right = 0, start
        pivot = a[start]
        while left < right:
            mid = left + ((right - left) >> 1)
            if less(pivot, a[mid]):
                right = mid
            else:
                left = mid + 1
        for p in range(start, left, -1):
            a[p] = a[p - 1]
        a[left] = pivot
    return a


def round_arc(g, cx, cy, r, a0, a1, color, width, caps=True):
    """Дуга (canvas arc + stroke): caps=True — круглые концы (lineCap='round'), иначе плоские ('butt')."""
    g.arc(cx, cy, r, a0, a1, color, width, caps)
