#!/usr/bin/env python3
"""Render reels from data/concepts/<key>.json with engine.html (8 templates, one JS timeline: seek(t)).

Layout is 1080x1920 (9:16) rendered at 2x: exported as 4K 2160x3840, 30 fps, H.264 High@5.1, CRF 15 (cap 24 Mbps), +faststart,
silent stereo AAC track (some uploaders choke on video-only files). Text stays in the safe zone:
top 270px, bottom 670px (y > 1250 is covered by caption/buttons), 65px sides.

  python3 make_reels.py                    -> every concept
  python3 make_reels.py 151-movers --preview  -> 4 still frames into work/ (fast check)
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

R = Path(__file__).parent
SITE = R / "site"; OUT = SITE / "reels"; OUT.mkdir(parents=True, exist_ok=True)
CON = R / "data" / "concepts"
WORK = R / "work"; WORK.mkdir(exist_ok=True)
FF = os.path.expanduser("~/video-tools/bin/ffmpeg")
FPS = 30
SCALE = 2   # frames rendered at 2160x3840 (4K) for crisp text, charts and card edges
ENGINE = (R / "engine.html").read_text()

def page_for(key):
    D = json.loads((CON / f"{key}.json").read_text())
    # engine runs from site/ so img/... paths resolve
    f = SITE / f"_render-{key}.html"
    f.write_text(ENGINE.replace("__DATA__", json.dumps(D)))
    return f, D

def render(keys, preview=False):
    with sync_playwright() as p:
        b = p.chromium.launch()
        for k in keys:
            f, D = page_for(k)
            pg = b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1 if preview else SCALE)
            pg.goto(f.as_uri()); pg.wait_for_load_state("networkidle"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(600)
            total = pg.evaluate("TOTAL")
            if preview:
                for name, t in ([("t1", 3.3), ("t2", 4.0), ("t3", 14.5), ("hold", total - 5)] if D.get("tpl") == "top12" else []) + [("hook0", 0.3), ("hook", 1.6), ("b1", 2.8 + 2.4), ("b2", 2.8 + 6.0), ("late", total - 4.0), ("end", total - .3)]:
                    pg.evaluate(f"seek({t})"); pg.screenshot(path=str(WORK / f"{k}-{name}.jpg"), type="jpeg", quality=85)
                pg.close(); f.unlink(); print("preview", k, f"{total:.1f}s", flush=True); continue
            n = int(total * FPS); tmp = Path(tempfile.mkdtemp())
            for i in range(n):
                pg.evaluate(f"seek({i / FPS})")
                pg.screenshot(path=str(tmp / f"f{i:05d}.jpg"), type="jpeg", quality=98, timeout=180000)
            out = OUT / f"{k}.mp4"
            # 4K master (2160x3840): IG/TikTok downscale it themselves, which keeps far more detail than re-compressing 1080p
            subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error",
                            "-framerate", str(FPS), "-i", str(tmp / "f%05d.jpg"),
                            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                            "-c:v", "libx264", "-profile:v", "high", "-level", "5.1", "-pix_fmt", "yuv420p",
                            "-crf", "18", "-maxrate", "16M", "-bufsize", "32M", "-preset", "slow", "-tune", "animation",
                            "-r", str(FPS), "-g", str(FPS), "-bf", "2", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
            pg.evaluate("seek(1.6)"); pg.screenshot(path=str(OUT / f"{k}-cover.jpg"), type="jpeg", quality=90, scale="css")
            shutil.rmtree(tmp); pg.close(); f.unlink()
            print(k, f"{total:.1f}s", f"{out.stat().st_size // 1024}KB", flush=True)
        b.close()

if __name__ == "__main__":
    keys = [a for a in sys.argv[1:] if not a.startswith("-")] or sorted(p.stem for p in CON.glob("*.json"))
    render(keys, preview="--preview" in sys.argv)
