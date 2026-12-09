"""Record the map's scripted flight (web/index.html?film) as a 1080x1350 video.

    uv run --with playwright src/record_film.py --stills 0 10.5 24.5   # check single frames first
    uv run --with playwright src/record_film.py                        # out/film/gaia-dr4-silent.mp4

Drives the installed Google Chrome through Playwright. Each frame calls film.frame(t) in the page
and pipes a screenshot straight into ffmpeg, so no frames are written to disk.
"""
import argparse
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web" / "index.html").as_uri() + "?film"
OUT = ROOT / "out" / "film"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", type=float, nargs="*", help="save these times (s) as PNGs and stop")
    ap.add_argument("--fps", type=int, default=60)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 540, "height": 675}, device_scale_factor=2)
        page.goto(PAGE)
        page.wait_for_function("window.film !== undefined")
        if args.stills is not None:
            for t in args.stills:
                page.evaluate(f"film.frame({t})")
                page.screenshot(path=OUT / f"still-{t:05.1f}.png")
                print("wrote", OUT / f"still-{t:05.1f}.png")
            return
        n = round(page.evaluate("film.duration") * args.fps)
        out = OUT / "gaia-dr4-silent.mp4"
        ff = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "png", "-framerate", str(args.fps),
             "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", str(out)],
            stdin=subprocess.PIPE)
        for i in range(n):
            page.evaluate(f"film.frame({i / args.fps})")
            ff.stdin.write(page.screenshot(type="png"))
            if i % (args.fps * 5) == 0:
                print(f"frame {i}/{n}", flush=True)
        ff.stdin.close()
        ff.wait()
        browser.close()
        print("wrote", out)


if __name__ == "__main__":
    main()
