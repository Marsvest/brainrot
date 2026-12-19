# Скачивает шрифты JS-версии (Inter и Unbounded, лицензия OFL) в fonts/ — чтобы текст в MP4
# совпадал с сайтом по начертанию. Без них рендер работает, но текст набирается Arial.
# Запуск: python fetch_fonts.py
import os
import urllib.request

BASE = 'https://raw.githubusercontent.com/google/fonts/main/ofl/'
FONTS = {
    'Inter[opsz,wght].ttf': BASE + 'inter/Inter%5Bopsz%2Cwght%5D.ttf',
    'Unbounded[wght].ttf': BASE + 'unbounded/Unbounded%5Bwght%5D.ttf',
}
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')


def main():
    os.makedirs(FONT_DIR, exist_ok=True)
    for name, url in FONTS.items():
        path = os.path.join(FONT_DIR, name)
        if os.path.exists(path) and os.path.getsize(path) > 100_000:
            print(f'уже есть: {path}')
            continue
        print(f'скачиваю {name}…')
        req = urllib.request.Request(url, headers={'User-Agent': 'brainrot-fetch-fonts'})
        with urllib.request.urlopen(req, timeout=60) as r, open(path, 'wb') as f:
            f.write(r.read())
        print(f'готово: {path} ({os.path.getsize(path) // 1024} КБ)')


if __name__ == '__main__':
    main()
