"""Quay màn hình app đang chạy theo kịch bản (Playwright + CDP screencast).

Cần: frontend http://localhost:3000, backend :8000, và một hồ sơ Edge đã đăng nhập (--profile).
Ghi khung hình JPEG + mốc thời gian vào --out, kèm canh.json (thời điểm bắt đầu từng lời thoại).
"""
import argparse, asyncio, base64, json, os, re, sys, time

from playwright.async_api import async_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kich_ban as kb

BASE = "http://localhost:3000"
GAP = 0.45  # nghỉ giữa hai câu

CURSOR_JS = r"""
(() => {
  if (window.__fakeCursor) return; window.__fakeCursor = true;
  const add = () => {
    const c = document.createElement('div');
    c.id = '__cursor';
    c.innerHTML = '<svg width="28" height="28" viewBox="0 0 24 24"><path d="M4 2 L4 19 L8.5 14.8 L11.6 21.5 L14.3 20.3 L11.2 13.7 L17.5 13.5 Z" fill="white" stroke="black" stroke-width="1.3" stroke-linejoin="round"/></svg>';
    Object.assign(c.style, {position:'fixed', left:'0px', top:'0px', zIndex:2147483647, pointerEvents:'none',
      transform:'translate(-3px,-2px)', filter:'drop-shadow(0 2px 3px rgba(0,0,0,.5))'});
    document.documentElement.appendChild(c);
    const pos = JSON.parse(sessionStorage.getItem('__cur') || '[800,450]');
    c.style.left = pos[0] + 'px'; c.style.top = pos[1] + 'px';
    document.addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px';
      sessionStorage.setItem('__cur', JSON.stringify([e.clientX, e.clientY])); }, true);
    document.addEventListener('mousedown', e => {
      const r = document.createElement('div');
      Object.assign(r.style, {position:'fixed', left:(e.clientX-18)+'px', top:(e.clientY-18)+'px', width:'36px', height:'36px',
        borderRadius:'50%', border:'3px solid rgba(196,167,255,.95)', zIndex:2147483646, pointerEvents:'none',
        transition:'transform .45s ease-out, opacity .45s ease-out'});
      document.documentElement.appendChild(r);
      requestAnimationFrame(() => { r.style.transform = 'scale(1.8)'; r.style.opacity = '0'; });
      setTimeout(() => r.remove(), 600);
    }, true);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', add); else add();
})();
"""


class Rec:
    def __init__(self, page, outdir, durations):
        self.page, self.out, self.dur = page, outdir, durations
        self.frames, self.t0, self.cues = [], None, []
        self.x, self.y = 800, 450
        self.scene_start = 0.0
        self.line_at = {}

    async def start(self):
        os.makedirs(os.path.join(self.out, "frames"), exist_ok=True)
        self.cdp = await self.page.context.new_cdp_session(self.page)
        self.cdp.on("Page.screencastFrame", lambda p: asyncio.ensure_future(self._frame(p)))
        await self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 88, "maxWidth": 1920, "maxHeight": 1080, "everyNthFrame": 1})
        self.t0 = time.time()

    async def _frame(self, p):
        ts = p["metadata"].get("timestamp", time.time())
        name = f"{len(self.frames):06d}.jpg"
        with open(os.path.join(self.out, "frames", name), "wb") as fh:
            fh.write(base64.b64decode(p["data"]))
        self.frames.append((ts, name))
        try:
            await self.cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]})
        except Exception:
            pass

    def now(self):
        return time.time() - self.t0

    # ----- lời thoại -----
    def begin_scene(self, sid, lines):
        self.scene_start = self.now() + 0.3
        self.line_at = {}
        t = self.scene_start
        for i, text in enumerate(lines):
            cid = f"{sid}-{i}"
            self.line_at[i] = t
            self.cues.append({"id": cid, "text": text, "start": t, "end": t + self.dur[cid]})
            t += self.dur[cid] + GAP
        self.scene_end = t + 0.2

    async def at(self, i, extra=0.0):
        """Chờ tới lúc câu thứ i bắt đầu (+extra giây)."""
        d = self.line_at[i] + extra - self.now()
        if d > 0:
            await asyncio.sleep(d)
        elif d < -0.05:  # thao tác chậm hơn dự kiến: lùi câu i và các câu sau
            late = -d
            first = len(self.cues) - len(self.line_at)
            for j in range(i, len(self.line_at)):
                self.line_at[j] += late
                self.cues[first + j]["start"] += late
                self.cues[first + j]["end"] += late
            self.scene_end += late

    async def end_scene(self):
        d = self.scene_end - self.now()
        if d > 0:
            await asyncio.sleep(d)

    # ----- chuột -----
    async def move(self, x, y, dur=0.7):
        steps = max(8, int(dur * 40))
        x0, y0 = self.x, self.y
        for k in range(1, steps + 1):
            t = k / steps
            e = t * t * (3 - 2 * t)
            await self.page.mouse.move(x0 + (x - x0) * e, y0 + (y - y0) * e)
            await asyncio.sleep(dur / steps)
        self.x, self.y = x, y

    async def move_to(self, loc, dur=0.7, dx=0.5, dy=0.5):
        await loc.scroll_into_view_if_needed()
        b = await loc.bounding_box()
        await self.move(b["x"] + b["width"] * dx, b["y"] + b["height"] * dy, dur)

    async def click(self, loc, dur=0.7):
        await self.move_to(loc, dur)
        await asyncio.sleep(0.15)
        await loc.click()
        b = await loc.bounding_box()
        if b:
            self.x, self.y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2

    async def scroll(self, total, dur=1.5):
        steps = max(10, int(dur * 30))
        for _ in range(steps):
            await self.page.mouse.wheel(0, total / steps)
            await asyncio.sleep(dur / steps)


async def run(a):
    durations = json.load(open(os.path.join(a.tts, "durations.json")))
    scenes = dict(kb.canh(a.ten))
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            a.profile, channel="msedge", headless=True, viewport={"width": 1600, "height": 900},
            device_scale_factor=1.2, args=["--autoplay-policy=no-user-gesture-required"])
        await ctx.add_init_script(CURSOR_JS)
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        await page.goto(BASE + "/", wait_until="networkidle", timeout=180000)
        await page.wait_for_timeout(2500)
        # làm nóng các trang để lần quay không phải chờ biên dịch
        for u in ["/search?q=test", "/identify", "/discover", "/library"]:
            await page.goto(BASE + u, wait_until="networkidle", timeout=180000)
        await page.goto(BASE + "/", wait_until="networkidle", timeout=180000)
        await page.wait_for_timeout(3000)

        r = Rec(page, a.out, durations)
        await r.start()

        # 1. Trang chủ
        r.begin_scene("trang_chu", scenes["trang_chu"])
        await r.move(700, 420, 1.0)
        await r.at(2)
        await r.move(430, 260, 0.8)
        await r.move(430, 560, 1.6)
        await r.move(1000, 420, 1.2)
        await r.at(3)
        await r.scroll(520, 1.8)
        await r.move(1250, 480, 1.0)
        await r.scroll(380, 1.4)
        await r.move(800, 600, 0.8)
        await r.end_scene()

        # 2. Tìm kiếm
        r.begin_scene("tim_kiem", scenes["tim_kiem"])
        box = page.get_by_placeholder("Tìm bài hát, nghệ sĩ hoặc album")
        await r.click(box, 0.8)
        await box.press_sequentially(a.query, delay=110)
        await asyncio.sleep(0.4)
        await box.press("Enter")
        await page.wait_for_url(re.compile("/search"), timeout=30000)
        await page.wait_for_load_state("networkidle")
        await r.at(1, 0.5)
        await r.move(520, 420, 0.8)
        await r.move(880, 470, 1.0)
        await r.end_scene()

        # 3. Nhận diện
        r.begin_scene("nhan_dien", scenes["nhan_dien"])
        await r.click(page.get_by_role("link", name=re.compile("^Nhận diện$")).first, 0.9)
        await page.wait_for_url(re.compile("/identify"))
        await page.wait_for_load_state("networkidle")
        sel = page.locator("select").filter(has=page.locator('option[value="landmark"]')).first
        await r.at(1, 0.3)
        await r.move_to(sel, 0.8)
        await asyncio.sleep(0.3)
        await sel.select_option("landmark")
        await r.at(2, 1.2)
        up = page.locator('label[for="audio-file"]')
        await r.move_to(up, 0.9)
        await asyncio.sleep(0.4)
        await page.locator("#audio-file").set_input_files(a.clip)
        await r.at(3)
        btn = page.get_by_role("button", name=re.compile("Nhận diện bài hát"))
        await r.click(btn, 0.7)
        await page.wait_for_function("() => document.body.innerText.includes('Đã tìm thấy kết quả phù hợp') || document.body.innerText.includes('Chưa tìm thấy bài hát')", timeout=120000)
        await asyncio.sleep(0.5)
        await r.at(4)
        await r.move(1250, 520, 0.6)
        await r.scroll(330, 1.0)
        song = page.get_by_text("Đã tìm thấy kết quả phù hợp").first
        await r.move_to(song, 0.8)
        spot = page.get_by_role("link", name=re.compile("Tìm bài này trên Spotify")).first
        if await spot.count():
            await r.move_to(spot, 1.0)
        await r.end_scene()

        # 4. Khám phá
        r.begin_scene("kham_pha", scenes["kham_pha"])
        await page.evaluate("window.scrollTo(0,0)")
        await r.click(page.get_by_role("link", name=re.compile("^Khám phá$")).first, 0.9)
        await page.wait_for_url(re.compile("/discover"))
        await page.wait_for_load_state("networkidle")
        await r.at(1, 0.5)
        await r.move(700, 420, 0.8)
        await r.move(1250, 500, 1.4)
        await r.scroll(450, 2.2)
        await r.move(800, 560, 1.0)
        await r.end_scene()

        # 5. Thư viện
        r.begin_scene("thu_vien", scenes["thu_vien"])
        await r.click(page.get_by_role("link", name=re.compile("^Thư viện$")).first, 0.9)
        await page.wait_for_url(re.compile("/library"))
        await page.wait_for_load_state("networkidle")
        await asyncio.sleep(1.0)
        for name in ["Yêu thích", "Đã nghe", "Playlist"]:
            tab = page.get_by_role("button", name=re.compile("^" + name)).first
            if await tab.count():
                await r.click(tab, 0.7)
                await asyncio.sleep(1.4)
        await r.end_scene()

        # 6. Kết
        r.begin_scene("ket", scenes["ket"])
        await r.click(page.get_by_role("link", name=re.compile("^Trang chủ$")).first, 0.9)
        await page.wait_for_load_state("networkidle")
        await r.move(980, 450, 1.5)
        await r.end_scene()
        await asyncio.sleep(0.8)
        total = r.now()
        await r.cdp.send("Page.stopScreencast")
        await asyncio.sleep(0.5)
        frames = [(ts - r.t0, n) for ts, n in r.frames]
        json.dump({"total": total, "frames": frames, "cues": r.cues}, open(os.path.join(a.out, "canh.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print("frames", len(frames), "total", round(total, 1))
        await ctx.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", required=True)
    ap.add_argument("--tts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--clip", required=True)
    ap.add_argument("--ten", default="Hoàng Văn Hoàng Đức")
    ap.add_argument("--query", default="Khó vẽ nụ cười")
    asyncio.run(run(ap.parse_args()))
