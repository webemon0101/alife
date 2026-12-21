#!/usr/bin/env python3
"""Fetch the newest videos of the YouTube channel and rewrite the
"最新の動画" block in index.html (between the LATEST markers).
Standard library only."""
import html, os, re, sys, urllib.request
import xml.etree.ElementTree as ET

CHANNEL = "UC1gOCSJOuLKCuvhdAg_GxEg"
COUNT = 4
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (latest-videos updater)"})
    return urllib.request.urlopen(req, timeout=30).read()


def shrink(path):
    """Downscale a thumbnail to at most 640x360 (needs Pillow; skipped if absent)."""
    try:
        from PIL import Image
    except ImportError:
        return
    im = Image.open(path).convert("RGB")
    if im.width > 640:
        im.thumbnail((640, 360))
        im.save(path, quality=82, optimize=True)


def main():
    root = ET.fromstring(get(FEED))
    vids = []
    for e in root.findall("a:entry", NS)[:COUNT]:
        vids.append((
            e.find("yt:videoId", NS).text,
            e.find("a:title", NS).text.strip(),
            e.find("a:published", NS).text[:10],
        ))
    if not vids:
        sys.exit("no videos found; leaving the page unchanged")

    outdir = os.path.join(ROOT, "img", "latest")
    os.makedirs(outdir, exist_ok=True)
    cards = []
    for vid, title, date in vids:
        path = os.path.join(outdir, vid + ".jpg")
        if not os.path.exists(path):
            data = None
            for q in ("maxresdefault", "mqdefault"):
                try:
                    data = get(f"https://i.ytimg.com/vi/{vid}/{q}.jpg")
                    break
                except Exception:
                    pass
            if data is None:
                sys.exit(f"thumbnail not available for {vid}")
            open(path, "wb").write(data)
        shrink(path)
        t = html.escape(title, quote=True)
        cards.append(
            f'      <a class="mv" href="https://youtu.be/{vid}" data-id="{vid}" target="_blank" rel="noopener">'
            f'<span class="thumb"><img src="img/latest/{vid}.jpg" alt="" width="640" height="360" loading="lazy"></span>'
            f'<b>{t}</b><span class="sub">{date.replace("-", "/")} 公開</span></a>'
        )

    p = os.path.join(ROOT, "index.html")
    s = open(p, "rb").read().decode("utf8")
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    block = "<!--LATEST-START-->\n" + "\n".join(cards) + "\n      <!--LATEST-END-->"
    new, n = re.subn(r"<!--LATEST-START-->.*?<!--LATEST-END-->", lambda m: block, s, flags=re.S)
    if n != 1:
        sys.exit("markers not found in index.html")
    if new != s:
        open(p, "wb").write(new.replace("\n", nl).encode("utf8"))
        print("index.html updated")
    else:
        print("no change")


if __name__ == "__main__":
    main()
