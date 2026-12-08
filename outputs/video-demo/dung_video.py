"""Dựng video demo giới thiệu Music Discovery Việt Nam.

Chạy:  python dung_video.py --ten "Họ Tên" --mssv 2251220024
Cần:   pillow, numpy, imageio-ffmpeg  (pip install pillow numpy imageio-ffmpeg)
Kết quả: Demo_MusicDiscoveryVN.mp4 trong cùng thư mục.
"""
import argparse, math, subprocess, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
ANH = HERE / "anh"
W, H, FPS = 1920, 1080, 30
FADE = 0.6  # giây chuyển cảnh

FONT = "C:/Windows/Fonts/"
def f(name, size): return ImageFont.truetype(FONT + name, size)
F_HERO = f("seguibl.ttf", 104)
F_H1 = f("segoeuib.ttf", 58)
F_H2 = f("seguisb.ttf", 34)
F_TXT = f("segoeui.ttf", 30)
F_SM = f("seguisb.ttf", 24)

BG = (15, 13, 22)
ACCENT = (196, 167, 255)
MUTED = (168, 160, 190)
WHITE = (245, 243, 250)


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


# ---------- nền ----------
def make_background():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.zeros((H, W, 3), np.float32) + np.array(BG, np.float32)
    for cx, cy, r, col, k in [
        (W * 0.12, H * 0.05, 900, (120, 80, 200), 0.55),
        (W * 0.95, H * 1.0, 1000, (90, 50, 160), 0.45),
    ]:
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
        g = np.clip(1 - d, 0, 1) ** 2 * k
        img += g[..., None] * (np.array(col, np.float32) - img) * 0.6
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")


BGIMG = make_background()


def logo(size):
    """Biểu tượng sóng âm giống logo của app."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=size // 4, fill=ACCENT)
    bars = [0.25, 0.5, 0.8, 0.55, 0.9, 0.45, 0.25]
    bw = size / 16
    gap = size / 9.5
    x0 = size / 2 - gap * 3
    for i, h in enumerate(bars):
        x = x0 + i * gap
        hh = h * size * 0.55
        d.rounded_rectangle((x - bw / 2, size / 2 - hh / 2, x + bw / 2, size / 2 + hh / 2),
                            radius=bw / 2, fill=(30, 20, 50))
    return im


def text_layer(lines):
    """lines: list (text, font, color, x, y, anchor)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for text, font, color, x, y, anchor in lines:
        d.text((x, y), text, font=font, fill=color, anchor=anchor)
    return im


def pill(text, font=F_SM):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = d.textbbox((0, 0), text, font=font)
    w, h = r - l + 40, 46
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=(196, 167, 255, 40), outline=(196, 167, 255, 140), width=2)
    dd.text((w / 2, h / 2), text, font=font, fill=ACCENT, anchor="mm")
    return im


def with_alpha(im, a):
    if a >= 0.999:
        return im
    r, g, b, al = im.split()
    al = al.point(lambda v: int(v * a))
    return Image.merge("RGBA", (r, g, b, al))


# ---------- khung ảnh chụp ----------
class Shot:
    """Ảnh chụp màn hình trong khung bo góc, zoom chậm (Ken Burns)."""

    def __init__(self, path, box, zoom=(1.0, 1.06), focus=(0.5, 0.5)):
        x0, y0, x1, y1 = box
        src = Image.open(path).convert("RGB")
        bw, bh = x1 - x0, y1 - y0
        s = min(bw / src.width, bh / src.height)
        self.fw, self.fh = int(src.width * s), int(src.height * s)
        self.x = x0 + (bw - self.fw) // 2
        self.y = y0 + (bh - self.fh) // 2
        self.zmax = zoom[1]
        self.zoom = zoom
        self.focus = focus
        # ảnh nguồn phóng sẵn để crop subpixel mượt
        self.big = src.resize((int(self.fw * self.zmax * 1.5), int(self.fh * self.zmax * 1.5)), Image.LANCZOS)
        rad = 18
        m = Image.new("L", (self.fw, self.fh), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, self.fw - 1, self.fh - 1), radius=rad, fill=255)
        self.mask = m
        # bóng + viền
        pad = 60
        sh = Image.new("RGBA", (self.fw + pad * 2, self.fh + pad * 2), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 14, pad + self.fw, pad + self.fh + 14), radius=rad, fill=(0, 0, 0, 170))
        self.shadow = sh.filter(ImageFilter.GaussianBlur(26))
        self.pad = pad
        bd = Image.new("RGBA", (self.fw, self.fh), (0, 0, 0, 0))
        ImageDraw.Draw(bd).rounded_rectangle((0, 0, self.fw - 1, self.fh - 1), radius=rad, outline=(196, 167, 255, 90), width=2)
        self.border = bd

    def render(self, base, p, alpha=1.0, dy=0):
        z = self.zoom[0] + (self.zoom[1] - self.zoom[0]) * p
        bw, bh = self.big.size
        cw, ch = bw / z, bh / z
        fx, fy = self.focus
        cx = bw / 2 + (fx - 0.5) * (bw - cw) * p * 2 if z > 1 else bw / 2
        cy = bh / 2 + (fy - 0.5) * (bh - ch) * p * 2 if z > 1 else bh / 2
        cx = min(max(cx, cw / 2), bw - cw / 2)
        cy = min(max(cy, ch / 2), bh - ch / 2)
        crop = self.big.resize((self.fw, self.fh), Image.BILINEAR,
                               box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
        layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        layer.alpha_composite(self.shadow, (self.x - self.pad, self.y - self.pad + dy))
        tile = crop.convert("RGBA")
        tile.putalpha(self.mask)
        tile.alpha_composite(self.border)
        layer.alpha_composite(tile, (self.x, self.y + dy))
        base.alpha_composite(with_alpha(layer, alpha))


# ---------- cảnh ----------
class Scene:
    dur = 5.0
    def frame(self, t):  # trả về Image RGBA
        raise NotImplementedError


class FeatureScene(Scene):
    def __init__(self, step, title, sub, shots, dur=7.0):
        self.dur = dur
        self.badge = pill(step)
        self.text = text_layer([
            (title, F_H1, WHITE, 120, 160, "ls"),
            (sub, F_TXT, MUTED, 120, 210, "ls"),
        ])
        self.shots = shots

    def frame(self, t):
        im = BGIMG.copy()
        a = ease(t / 0.8)
        im.alpha_composite(with_alpha(self.badge, a), (120, 40 + int((1 - a) * 12)))
        tl = with_alpha(self.text, a)
        im.alpha_composite(tl, (0, int((1 - a) * 20)))
        for i, s in enumerate(self.shots):
            sa = ease((t - 0.25 - i * 0.35) / 0.9)
            s.render(im, t / self.dur, alpha=sa, dy=int((1 - sa) * 40))
        return im


class TitleScene(Scene):
    def __init__(self, lines, dur=5.0, show_logo=True, bars=True):
        self.dur = dur
        self.lines = lines  # (text, font, color, y)
        self.logo = logo(150) if show_logo else None
        self.bars = bars

    def frame(self, t):
        im = BGIMG.copy()
        d = ImageDraw.Draw(im)
        if self.bars:  # sóng âm động phía dưới
            n = 64
            for i in range(n):
                x = W / 2 + (i - n / 2) * 26
                h = 20 + 70 * abs(math.sin(t * 2.2 + i * 0.45)) * (0.5 + 0.5 * math.sin(i * 0.21 + t))
                h *= ease(t / 1.0)
                d.rounded_rectangle((x - 6, 960 - h / 2, x + 6, 960 + h / 2), radius=6, fill=(196, 167, 255, 70))
        y_off = 0
        if self.logo is not None:
            a = ease(t / 0.7)
            lg = with_alpha(self.logo, a)
            im.alpha_composite(lg, (W // 2 - 75, 150 + int((1 - a) * 20)))
        for i, (text, font, color, y) in enumerate(self.lines):
            a = ease((t - 0.25 - i * 0.2) / 0.8)
            layer = text_layer([(text, font, color, W // 2, y, "mm")])
            im.alpha_composite(with_alpha(layer, a), (0, int((1 - a) * 24)))
        return im


class StackScene(Scene):
    """Công nghệ sử dụng: các thẻ hiện lần lượt."""
    def __init__(self, items, dur=6.0):
        self.dur = dur
        self.items = items
        self.head = text_layer([
            ("Công nghệ sử dụng", F_H1, WHITE, W // 2, 260, "mm"),
            ("Kiến trúc tách lớp: giao diện, dịch vụ xử lý âm thanh và dữ liệu người dùng", F_TXT, MUTED, W // 2, 325, "mm"),
        ])
        self.cards = []
        cw, ch = 400, 210
        for name, desc in items:
            c = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            d = ImageDraw.Draw(c)
            d.rounded_rectangle((0, 0, cw - 1, ch - 1), radius=26, fill=(32, 27, 46, 235), outline=(196, 167, 255, 110), width=2)
            d.text((34, 62), name, font=F_H2, fill=ACCENT, anchor="ls")
            y = 120
            for line in desc:
                d.text((34, y), "• " + line, font=F_SM, fill=WHITE, anchor="ls")
                y += 44
            self.cards.append(c)

    def frame(self, t):
        im = BGIMG.copy()
        a = ease(t / 0.7)
        im.alpha_composite(with_alpha(self.head, a), (0, int((1 - a) * 20)))
        n = len(self.cards)
        total = n * 400 + (n - 1) * 36
        x0 = (W - total) // 2
        for i, c in enumerate(self.cards):
            ca = ease((t - 0.4 - i * 0.25) / 0.8)
            im.alpha_composite(with_alpha(c, ca), (x0 + i * 436, 450 + int((1 - ca) * 50)))
        return im


# ---------- âm nhạc nền (tự tổng hợp, không bản quyền) ----------
def make_music(seconds, path):
    sr = 44100
    n = int(seconds * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    # vòng hợp âm Am - F - C - G, mỗi hợp âm 4 giây
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    beat = 4.0
    for k in range(int(seconds // beat) + 1):
        notes = chords[k % 4]
        s0 = int(k * beat * sr)
        s1 = min(n, int((k + 1) * beat * sr + sr * 1.5))
        if s0 >= n:
            break
        tt = np.arange(s1 - s0) / sr
        env = np.minimum(1, tt / 0.8) * np.exp(-tt / 3.5)
        for m in notes + [notes[0] - 12]:
            fr = 440 * 2 ** ((m - 69) / 12)
            out[s0:s1] += env * (np.sin(2 * np.pi * fr * tt) + 0.25 * np.sin(4 * np.pi * fr * tt)) * 0.06
        # nốt arpeggio nhẹ
        for j in range(8):
            a0 = s0 + int(j * beat / 8 * sr)
            a1 = min(n, a0 + int(0.6 * sr))
            if a0 >= n:
                break
            ta = np.arange(a1 - a0) / sr
            m = notes[j % 3] + 12
            fr = 440 * 2 ** ((m - 69) / 12)
            out[a0:a1] += np.sin(2 * np.pi * fr * ta) * np.exp(-ta / 0.18) * 0.045
    # vang đơn giản
    d = int(0.23 * sr)
    for g in (0.35, 0.2):
        out[d:] += out[:-d] * g
        d *= 2
    fade = np.minimum(1, np.minimum(t / 2.0, (seconds - t) / 3.0))
    out *= np.clip(fade, 0, 1)
    out = out / (np.abs(out).max() + 1e-9) * 0.5
    pcm = (out * 32767).astype(np.int16)
    st = np.stack([pcm, pcm], axis=1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(st.tobytes())


# ---------- kịch bản ----------
def build_scenes(ten, mssv):
    box1 = (120, 255, 1800, 1040)
    ident = (" · MSSV " + mssv) if mssv else ""
    return [
        TitleScene([
            ("Music Discovery Việt Nam", F_HERO, WHITE, 420),
            ("Ứng dụng nhận diện và gợi ý âm nhạc", F_H2, ACCENT, 510),
            (f"Thực hiện: {ten}{ident}", F_TXT, MUTED, 600),
        ], dur=5.5),
        TitleScene([
            ("Nghe một giai điệu hay", F_H1, WHITE, 380),
            ("mà không biết tên bài hát?", F_H1, ACCENT, 460),
            ("Thu âm vài giây, nhận diện bài hát, rồi khám phá thêm nhạc hợp gu.", F_TXT, MUTED, 560),
        ], dur=4.5, show_logo=False),
        FeatureScene("01 · Trang chủ", "Nghe ngay",
                     "Bài nổi bật, chọn nhanh theo nghệ sĩ và các kệ nhạc theo thể loại.",
                     [Shot(ANH / "trang-chu.png", box1, focus=(0.45, 0.35))], dur=7),
        FeatureScene("02 · Tìm kiếm", "Tìm kiếm trên Spotify",
                     "Tìm bài hát, nghệ sĩ, album; nghe bằng trình phát nhúng hoặc mở Spotify.",
                     [Shot(ANH / "bc-43.png", box1, focus=(0.3, 0.3))], dur=7),
        FeatureScene("03 · Nhận diện", "Nhận diện bài hát",
                     "Thu âm qua micro hoặc tải tệp WAV 5–15 giây, chọn phương pháp nhận diện.",
                     [Shot(ANH / "bc-48.png", box1, focus=(0.35, 0.6))], dur=7),
        FeatureScene("03 · Nhận diện", "So sánh ba phương pháp",
                     "Landmark kiểu Shazam, MFCC + DTW và Audio Embedding AI (CLAP) trên kho 800 bản thu.",
                     [Shot(ANH / "bc-50.png", (120, 255, 955, 1030), zoom=(1.0, 1.03)),
                      Shot(ANH / "bc-51.png", (985, 255, 1800, 1030), zoom=(1.0, 1.03))], dur=8),
        FeatureScene("03 · Thuật toán", "Dấu vân tay âm thanh",
                     "Tìm đỉnh phổ trên spectrogram, ghép cặp mốc tần số – thời gian để tra cứu nhanh.",
                     [Shot(ANH / "bc-5.png", box1, zoom=(1.0, 1.05))], dur=6),
        FeatureScene("04 · Khám phá", "Gợi ý theo gu của bạn",
                     "Content-based: xếp theo độ tương đồng về nghệ sĩ, thể loại, mood và thẻ nhạc.",
                     [Shot(ANH / "bc-44.png", box1, zoom=(1.0, 1.08), focus=(0.3, 0.4))], dur=7),
        FeatureScene("05 · Thư viện", "Thư viện cá nhân",
                     "Playlist, bài yêu thích và lịch sử nghe, lưu riêng cho từng tài khoản.",
                     [Shot(ANH / "bc-55.png", (120, 255, 1800, 635), zoom=(1.0, 1.02)),
                      Shot(ANH / "bc-56.png", (120, 660, 1800, 1040), zoom=(1.0, 1.02))], dur=7),
        StackScene([
            ("Next.js 14", ["App Router, TypeScript", "Tailwind CSS"]),
            ("FastAPI", ["Xử lý & nhận diện âm thanh", "API gợi ý nhạc"]),
            ("Supabase", ["Auth, PostgreSQL", "RLS bảo vệ dữ liệu"]),
            ("Spotify", ["Web API tìm kiếm", "Web Playback SDK"]),
        ], dur=6.5),
        FeatureScene("06 · Kiểm thử", "Kiểm thử tự động",
                     "Backend: 170 test đạt (pytest) · Frontend: 36 test đạt (Vitest).",
                     [Shot(ANH / "bc-57.png", (120, 255, 1180, 1030), zoom=(1.0, 1.03)),
                      Shot(ANH / "bc-58.png", (1210, 255, 1800, 1030), zoom=(1.0, 1.03))], dur=6),
        TitleScene([
            ("Music Discovery Việt Nam", F_H1, WHITE, 400),
            ("Nhận diện · Tìm kiếm · Gợi ý · Thư viện", F_H2, ACCENT, 475),
            (f"{ten}{ident}", F_TXT, WHITE, 580),
            ("Cảm ơn thầy cô và các bạn đã theo dõi!", F_TXT, MUTED, 635),
        ], dur=6),
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ten", default="Hoàng Văn Hoàng Đức")
    ap.add_argument("--mssv", default="2251220024")
    ap.add_argument("--out", default=str(HERE / "Demo_MusicDiscoveryVN.mp4"))
    a = ap.parse_args()

    scenes = build_scenes(a.ten, a.mssv)
    starts, t = [], 0.0
    for i, s in enumerate(scenes):
        starts.append(t)
        t += s.dur - (FADE if i < len(scenes) - 1 else 0)
    total = t
    wav = HERE / "_nhac_nen.wav"
    make_music(total, wav)

    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", a.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    nframes = int(total * FPS)
    for k in range(nframes):
        tt = k / FPS
        idx = max(i for i in range(len(scenes)) if starts[i] <= tt)
        s = scenes[idx]
        fr = s.frame(tt - starts[idx])
        # chuyển cảnh: hòa trộn với cảnh trước trong FADE giây đầu
        if idx > 0 and tt - starts[idx] < FADE:
            prev = scenes[idx - 1]
            pf = prev.frame(tt - starts[idx - 1])
            fr = Image.blend(pf, fr, ease((tt - starts[idx]) / FADE))
        if tt < 0.6:
            fr = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), fr, tt / 0.6)
        if total - tt < 1.0:
            fr = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), fr, max(0, (total - tt) / 1.0))
        proc.stdin.write(fr.convert("RGB").tobytes())
        if k % 150 == 0:
            print(f"{k}/{nframes}", flush=True)
    proc.stdin.close()
    proc.wait()
    wav.unlink(missing_ok=True)
    print("Xong:", a.out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
