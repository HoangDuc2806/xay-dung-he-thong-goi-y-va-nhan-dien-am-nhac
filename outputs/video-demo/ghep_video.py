"""Ghép bản quay màn hình + lời thuyết minh + phụ đề + nhạc nền thành MP4.

Dùng sau quay_man_hinh.py:
  python ghep_video.py --rec <thu-muc-quay> --tts <thu-muc-tts> --ten "Họ Tên" --mssv 2251220024
"""
import argparse, json, os, subprocess, wave

import numpy as np
from PIL import Image, ImageDraw
import imageio_ffmpeg

import dung_video as dv

W, H, FPS = 1920, 1080, 30
INTRO, OUTRO = 4.0, 4.5
SR = 44100


def read_wav(path):
    w = wave.open(path)
    sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
    a = np.frombuffer(w.readframes(n), np.int16).astype(np.float32) / 32768
    if ch > 1:
        a = a.reshape(-1, ch).mean(1)
    if sr != SR:  # nội suy tuyến tính
        t = np.arange(int(len(a) * SR / sr)) * sr / SR
        a = np.interp(t, np.arange(len(a)), a)
    return a


def wrap(text, font, maxw, draw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def subtitle_layer(text):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    font = dv.F_TXT.font_variant(size=38)
    lines = wrap(text, font, 1500, d)
    lh = 52
    total = lh * len(lines) + 28
    y0 = H - 70 - total
    widest = max(d.textlength(l, font=font) for l in lines)
    d.rounded_rectangle((W / 2 - widest / 2 - 30, y0, W / 2 + widest / 2 + 30, y0 + total), radius=18, fill=(10, 8, 16, 200))
    for i, l in enumerate(lines):
        d.text((W / 2, y0 + 14 + lh * i + lh / 2), l, font=font, fill=(250, 248, 255), anchor="mm")
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", required=True)
    ap.add_argument("--tts", required=True)
    ap.add_argument("--ten", default="Hoàng Văn Hoàng Đức")
    ap.add_argument("--mssv", default="2251220024")
    ap.add_argument("--out", default=os.path.join(dv.HERE, "Demo_MusicDiscoveryVN_QuayManHinh.mp4"))
    ap.add_argument("--no-subs", action="store_true")
    a = ap.parse_args()

    meta = json.load(open(os.path.join(a.rec, "canh.json"), encoding="utf-8"))
    frames, cues, rec_total = meta["frames"], meta["cues"], meta["total"]
    ident = (" · MSSV " + a.mssv) if a.mssv else ""
    intro = dv.TitleScene([
        ("Music Discovery Việt Nam", dv.F_HERO, dv.WHITE, 420),
        ("Demo sản phẩm · Nhận diện và gợi ý âm nhạc", dv.F_H2, dv.ACCENT, 510),
        (f"Thực hiện: {a.ten}{ident}", dv.F_TXT, dv.MUTED, 600),
    ], dur=INTRO)
    outro = dv.TitleScene([
        ("Cảm ơn đã theo dõi!", dv.F_H1, dv.WHITE, 410),
        ("Music Discovery Việt Nam", dv.F_H2, dv.ACCENT, 485),
        (f"{a.ten}{ident}", dv.F_TXT, dv.MUTED, 580),
    ], dur=OUTRO)
    total = INTRO + rec_total + OUTRO

    # ---- âm thanh ----
    n = int(total * SR) + SR
    voice = np.zeros(n, np.float32)
    for c in cues:
        clip = read_wav(os.path.join(a.tts, c["id"] + ".wav"))
        s = int((INTRO + c["start"]) * SR)
        voice[s:s + len(clip)] += clip[: max(0, n - s)]
    voice = voice / (np.abs(voice).max() + 1e-9) * 0.9
    music_path = os.path.join(a.rec, "_nhac.wav")
    dv.make_music(total, music_path)
    music = read_wav(music_path)
    music = np.pad(music, (0, max(0, n - len(music))))[:n]
    # hạ nhạc khi có lời nói
    env = np.convolve((np.abs(voice) > 0.02).astype(np.float32), np.ones(SR // 2) / (SR // 2), mode="same")
    duck = 0.32 - 0.22 * np.clip(env * 3, 0, 1)
    mix = np.clip(voice + music * duck, -1, 1)
    pcm = (mix * 32767).astype(np.int16)
    audio_path = os.path.join(a.rec, "_tieng.wav")
    with wave.open(audio_path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

    # ---- hình ----
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", audio_path, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", a.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    subs = {}
    fi, cache_name, cache_img = 0, None, None
    black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    nf = int(total * FPS)
    for k in range(nf):
        t = k / FPS
        if t < INTRO:
            im = intro.frame(t)
            if t < 0.6:
                im = Image.blend(black, im, t / 0.6)
        elif t < INTRO + rec_total:
            rt = t - INTRO
            while fi + 1 < len(frames) and frames[fi + 1][0] <= rt:
                fi += 1
            name = frames[fi][1]
            if name != cache_name:
                img = Image.open(os.path.join(a.rec, "frames", name)).convert("RGBA")
                if img.size != (W, H):
                    img = img.resize((W, H), Image.LANCZOS)
                cache_name, cache_img = name, img
            im = cache_img.copy()
            if not a.no_subs:
                for c in cues:
                    if c["start"] - 0.1 <= rt <= c["end"] + 0.25:
                        if c["id"] not in subs:
                            subs[c["id"]] = subtitle_layer(c["text"])
                        im.alpha_composite(subs[c["id"]])
                        break
            if rt < 0.5:  # chuyển từ thẻ mở đầu
                im = Image.blend(intro.frame(INTRO), im, rt / 0.5)
        else:
            ot = t - INTRO - rec_total
            im = outro.frame(ot)
            if ot < 0.5:
                last = cache_img if cache_img is not None else black
                im = Image.blend(last, im, ot / 0.5)
            if total - t < 1.0:
                im = Image.blend(black, im, max(0, total - t))
        proc.stdin.write(im.convert("RGB").tobytes())
        if k % 300 == 0:
            print(f"{k}/{nf}", flush=True)
    proc.stdin.close(); proc.wait()
    for p in (audio_path, music_path):
        os.remove(p)
    print("Xong:", a.out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
