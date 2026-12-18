<div align="center">

# ◎ Генератор залипалок · Satisfying Video Generator

**Бесплатный open-source генератор залипательных видео с физикой шариков для нижней половины нарезок TikTok, YouTube Shorts и Reels.**
18 пресетов, рандом в один клик, запись MP4 1080×1920 прямо в браузере — без регистрации, сервера и водяных знаков.

[![Открыть сайт](https://img.shields.io/badge/▶_Открыть-yurchik228336.github.io%2Fzalipalki-8b5cf6?style=for-the-badge)](https://yurchik228336.github.io/zalipalki/)

[![Deploy](https://github.com/yurchik228336/zalipalki/actions/workflows/deploy.yml/badge.svg)](https://github.com/yurchik228336/zalipalki/actions/workflows/deploy.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-a78bfa.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/yurchik228336/zalipalki?color=ec4899)](https://github.com/yurchik228336/zalipalki/releases)
[![Stars](https://img.shields.io/github/stars/yurchik228336/zalipalki?style=social)](https://github.com/yurchik228336/zalipalki/stargazers)
![Vanilla JS](https://img.shields.io/badge/vanilla-JavaScript-f7df1e?logo=javascript&logoColor=black)
![Vite](https://img.shields.io/badge/build-Vite-646cff?logo=vite&logoColor=white)
![PWA](https://img.shields.io/badge/PWA-офлайн-5a0fc8)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-22c55e.svg)](https://github.com/yurchik228336/zalipalki/pulls)

![Демо: залипательные анимации](docs/demo.gif)

</div>

## Что это

Формат «сверху — стример, подкаст или фильм, снизу — залипалка» удерживает зрителя до конца ролика. **Генератор залипалок** делает такие **satisfying-видео** сам: выбираешь пресет, жмёшь 🎲 **Рандом**, пока не понравится, и ⏺ **Записать видео** — получаешь готовый MP4/WebM 1080×1920 для CapCut, Premiere или DaVinci Resolve.

👉 **Сайт:** https://yurchik228336.github.io/zalipalki/

![Скриншот интерфейса](docs/screenshot.png)

## 18 пресетов

| Категория | Пресет | Что происходит |
|---|---|---|
| 🌀 Кольца и отскоки | **Побег из колец** | Шарик пробивает вращающиеся кольца по одному, кольцо осыпается осколками |
| | **Шарик в кольцах (наш)** | Шарик-персонаж с глазками бьётся о радужные кольца, каждый удар — нота |
| | **Комета в кольцах** | Комета крошит сегменты колец; мишень в центре поджигает комету |
| | **Растущий шарик** 🆕 | Шарик в крутящемся многоугольнике растёт с каждым ударом, пока не лопнет |
| 🧬 Размножение | **Ловушки-размножители** | Две ловушки крутятся навстречу; зажатый шарик размножается |
| | **Шахта с шипами** | Фигуры плавают между шипами, вылет через выход — две новые сверху |
| | **Множители x1-x4** | Шарики сыплются в качающиеся желоба, ворота xN дают N шариков |
| | **Плинко** 🆕 | Доска Гальтона с лузами-множителями и гистограммой |
| | **Цепная реакция** 🆕 | Каждый сбежавший из круга шарик превращается в два новых |
| ⚔️ Битвы и разрушение | **Разбивалка** | Шар-разрушитель прорубает мозаику из тысяч шариков |
| | **Лазерные битвы** | Шарики с орбитальными пушками палят лазерами до последнего выжившего |
| | **Гонка шариков** 🆕 | Цветные шарики несутся сквозь крутящиеся лопасти к финишу, пьедестал призёров |
| | **Битва красок** 🆕 | Pong Wars: шарики захватывают клетки чужого цвета, территория качается |
| 🌈 Гипноз и рисование | **Неоновый калейдоскоп** 🆕 | Шарики рисуют неоновые линии с симметрией — получается мандала |
| | **Спирограф** 🆕 | Спирограф, гармонограф и роза рисуются светящимся пером |
| | **Волна маятников** 🆕 | Маятники расходятся в змейку и снова сходятся в линию |
| | **Песочные часы** 🆕 | Разноцветный песок пересыпается слоями, часы переворачиваются |
| | **DVD-логотип** 🆕 | Тот самый логотип, который (гарантированно!) попадает в угол |

У каждого пресета 8–17 настроек (слайдеры, цвета, переключатели, списки), кнопки **🎲 Рандом** и **По умолчанию**. Карточки фильтруются по категориям и ищутся поиском.

## Возможности

- 🎬 **Запись видео** 1080×1920 / 720×1280, 30 или 60 fps, 5–60 секунд, **MP4** (Chrome/Edge) или **WebM**. Весь кадр 9:16, квадрат или только нижняя половина 1080×960.
- 📸 **PNG-скриншот** кадра.
- 🔊 **Звуки** на WebAudio (по умолчанию выключены) — генерируются на лету и попадают в запись.
- 🌱 **Сид**: одинаковые «пресет + параметры + сид» всегда дают одну и ту же анимацию.
- 🔗 **Ссылка с настройками** — все параметры зашиты в адрес. ⭐ **Избранное** в браузере.
- 🔢 **Счётчики** и **текст сверху** («Сколько колец пробьёт?») прямо в видео.
- ⛶ **Чистый полноэкранный режим** для записи через OBS, пауза, скорость 0.25×–3×.
- ✨ Свечение, частицы, хвосты, тряска экрана, 4 фона, живые превью на карточках.
- 📱 Работает на телефоне, устанавливается как **приложение (PWA)** и открывается **офлайн**.
- ⌨️ `Пробел` пауза · `R` перезапуск · `G` рандом · `F` чистый режим · `S` скриншот.

## Совместимость

- Лучше всего — **Chrome / Edge** (запись сразу в MP4 H.264). Firefox пишет WebM.
- Запись идёт в реальном времени: 15-секундный ролик пишется 15 секунд. Не сворачивай вкладку во время записи.
- В Chrome звук в MP4 кодируется в Opus — если монтажка его не открывает, пиши без звука или в WebM.

## Запуск локально

```bash
git clone https://github.com/yurchik228336/zalipalki.git
cd zalipalki
npm install
npm run dev      # http://localhost:5173
npm run build    # сборка в dist/
```

Никаких зависимостей в рантайме — чистый JavaScript + Canvas 2D + собственная физика. Сборка — [Vite](https://vitejs.dev), деплой на GitHub Pages через GitHub Actions.

## Как добавить свой пресет

Каждый пресет — отдельный модуль в `src/presets/` с одним интерфейсом:

```js
export default {
  id: 'my-preset',
  cat: 'rings',                    // rings | multiply | battle | art
  title: 'Мой пресет',
  desc: 'Короткое описание',
  params: [
    { key: 'speed', label: 'Скорость', type: 'range', min: 0, max: 100, step: 1, def: 50, rand: [20, 80] },
    { key: 'color', label: 'Цвет', type: 'color', def: '#8b5cf6' },
    { key: 'trail', label: 'След', type: 'toggle', def: true },
    { key: 'shape', label: 'Форма', type: 'select', def: 'a', options: [['a', 'Круг'], ['b', 'Квадрат']] },
    { key: 'label', label: 'Текст', type: 'text', def: 'DVD' },
  ],
  create(params, api) {            // api: { rng, cx, cy, fx (частицы), shake(), sound() }
    return {
      step(dt) { /* физика, фиксированный шаг 1/120 с */ },
      render(ctx) { /* рисуем в мировых координатах 1080×1920 */ },
      stats: () => [['Шариков', 42]],
      finished: false,             // true → автоперезапуск
    };
  },
};
```

Добавь его в `src/presets/index.js` — слайдеры, рандом, ссылки, превью и запись подхватятся автоматически.

```
src/
  engine/     stage.js (цикл, фон, свечение, оверлеи), physics.js, fx.js (частицы),
              audio.js (WebAudio), recorder.js (MediaRecorder), rng.js, color.js
  presets/    по модулю на пресет + общие ringCore.js и segRing.js
  params.js   значения по умолчанию, рандом по сиду, кодирование в ссылку
  main.js     интерфейс
public/       иконки, manifest, sw.js (офлайн), robots.txt, sitemap.xml, og.jpg
```

## Python-рендер (CLI)

Ветка `python` — тот же генератор, переписанный на Python + PIL: те же 18 пресетов, физика один в один,
офлайн-рендер MP4 1080×1920 со синтезированным звуком через ffmpeg.

```bash
pip install -r requirements.txt
python fetch_fonts.py                              # шрифты Inter/Unbounded как на сайте (иначе текст будет Arial)
python main.py plinko --seed 42 --seconds 10       # → zalip_plinko_42.mp4
python render_all.py                               # все пресеты в renders/
python test_smoke.py                               # самопроверка: детерминизм, кадр, звук, mp4
```

### Перенос пресетов и точность

Все 18 пресетов перенесены на Python: физика и рендер повторяют JS-версию один в один.
Отличие — доля пикселей кадра (в %), где Python-рендер отклоняется от JS больше чем на 24/255
по каналу цвета. Замер: одинаковый сид 42, 10 секунд (300 кадров, 30 fps), инструмент `compare/compare.py`.

| Пресет | Среднее отличие, % | Максимальное отличие, % |
|---|---|---|
| Цепная реакция | 0.12 | 0.16 |
| Растущий шарик | 0.30 | 0.59 |
| Волна маятников | 0.54 | 0.70 |
| Плинко | 0.60 | 0.65 |
| Шарик в кольцах (наш) | 0.68 | 0.83 |
| Шахта с шипами | 0.72 | 0.85 |
| Побег из колец | 0.78 | 1.38 |
| Множители x1-x4 | 0.97 | 2.30 |
| Спирограф | 1.56 | 2.47 |
| Ловушки-размножители | 1.65 | 7.71 |
| Битва красок | 3.55 | 3.83 |
| Песочные часы | 3.71 | 6.01 |
| DVD-логотип | 4.47 | 7.18 |
| Гонка шариков | 4.84 | 10.85 |
| Комета в кольцах | 8.18 | 15.31 |
| Лазерные битвы | 11.05 | 15.32 |
| Неоновый калейдоскоп | 15.94 | 23.59 |
| Разбивалка | 18.61 | 24.76 |
| **В среднем по всем пресетам** | **4.35** | **24.76** |

Максимум — худший кадр из 300. Хаотичные пресеты (Разбивалка, Неоновый калейдоскоп, Лазерные битвы)
сильно чувствительны к порядку вычислений с плавающей точкой: после первого расхождения траектории
шариков расходятся, хотя визуально картина остаётся той же. Детерминированные пресеты (цепочки,
маятники, плинко) совпадают с JS почти пиксель в пиксель.

## Лицензия

[MIT](LICENSE) — используй, форкай, вставляй в свои ролики сколько угодно, в том числе в монетизируемые.

**Ключевые слова:** генератор залипалок, залипательные видео, видео для нарезок, нижняя половина нарезки, фон для нарезок стримов, физика шариков, шарик в кольцах, контент-ферма, split screen, TikTok, YouTube Shorts, Reels, VK Клипы.

---

## English

**Zalipalki** ("satisfying things" in Russian slang) is a free, open-source **satisfying video generator** that runs entirely in your browser. It renders 18 looping physics animations — ball escaping rotating rings, Plinko / Galton board, multiplying balls, smasher, laser battles, marble race, Pong Wars color battle, neon kaleidoscope, spirograph, pendulum wave, hourglass sand, the DVD logo — designed for the **bottom half of split-screen TikTok / YouTube Shorts / Instagram Reels** videos (stream clips, podcast clips).

- One-click **video export** (MP4 H.264 or WebM, 1080×1920, 30/60 fps) via `canvas.captureStream()` + `MediaRecorder`; PNG screenshots.
- Randomize with **reproducible seeds**, shareable URLs, favorites, optional WebAudio sound, on-screen counters and captions.
- Installable **PWA**, works offline, no backend, no runtime dependencies, MIT licensed.

**Live demo:** https://yurchik228336.github.io/zalipalki/

Keywords: satisfying video generator, satisfying physics simulation, split screen background, tiktok bottom video, brainrot gameplay alternative, bouncing ball in rings, canvas physics, javascript.
