# Офлайн-рендер: симуляция → кадры → ffmpeg (rawvideo) → MP4, звук → WAV → мукс.
import os
import shutil
import subprocess
import sys
from PIL import Image
from .stage import Stage, AREAS
from .audio import Sound, write_wav

def render_video(preset, params, seed, *, seconds=10, fps=30, res=(1080, 1920), ss=2,
                 area='full', glow=0.55, bg='black', title='', counters=False, speed=1,
                 sound=True, out='out.mp4', quiet=False):
    ff = shutil.which('ffmpeg')
    if not ff:
        sys.exit('ffmpeg не найден в PATH. Установи его (https://ffmpeg.org) и повтори.')
    stage = Stage(audio=Sound(seed) if sound else None, ss=ss)
    st = stage.settings
    st['glow'] = glow; st['bg'] = bg; st['title'] = title
    st['counters'] = counters; st['area'] = area
    stage.speed = speed
    stage.load(preset, params, seed)

    ex_w, ex_h = res
    ar = AREAS[area]
    total = round(seconds * fps)
    tmp = out + '.tmp.mp4'
    proc = subprocess.Popen(
        [ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
         '-s', f'{ex_w}x{ex_h}', '-r', str(fps), '-i', '-',
         '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', tmp],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    def frame_bytes():
        frame = stage.render_frame()
        crop = frame.crop((ar['x'], ar['y'], ar['x'] + ar['w'], ar['y'] + ar['h']))
        if crop.size != (ex_w, ex_h):
            crop = crop.resize((ex_w, ex_h), Image.BILINEAR)
        return crop.convert('RGB').tobytes()

    try:
        for f in range(total):
            stage.update(1 / fps)
            proc.stdin.write(frame_bytes())
            if not quiet and (f % 10 == 0 or f == total - 1):
                print(f'\r  кадр {f + 1}/{total}', end='', flush=True)
    except OSError:
        if proc.poll() is None:  # ffmpeg жив — ошибка не в нём, не глушить
            raise
    finally:
        try:
            proc.stdin.close()  # при мёртвом ffmpeg close может сам упасть — не маскировать его ошибку
        except OSError:
            pass
        err = proc.stderr.read().decode(errors='replace')
        code = proc.wait()
        proc.stderr.close()
    if code != 0:
        if os.path.exists(tmp):
            os.remove(tmp)
        sys.exit(f'ffmpeg (видео) упал с кодом {code}:\n{err}')
    if not quiet:
        print()

    if stage.audio and stage.audio.events:
        wav_path = out + '.tmp.wav'
        write_wav(wav_path, stage.audio.render(total / fps), stage.audio.sr)
        mux = subprocess.run(
            [ff, '-y', '-loglevel', 'error', '-i', tmp, '-i', wav_path,
             '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', out],
            capture_output=True, text=True)
        if mux.returncode != 0:
            sys.exit(f'ffmpeg (мукс) упал:\n{mux.stderr}\n(промежуточные файлы сохранены: {tmp}, {wav_path})')
        os.remove(wav_path)
        os.remove(tmp)
    else:
        os.replace(tmp, out)
    if not quiet:
        print(f'Готово: {out} ({total} кадров, {ex_w}×{ex_h}@{fps}, звук: {"да" if sound else "нет"})')
    return out
