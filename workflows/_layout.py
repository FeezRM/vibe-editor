"""One vertical picture layout. Plans supply content and timing, never geometry."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from _motion import ROOT, decode, ease

WIDTH, HEIGHT = 880, 495
X, Y = (1080-WIDTH)//2, 990
BASELINE = 938
MAX_WIDTH = 760
COLOR = "#ffea59"
WHITE = "#f8f5ee"
DEFAULT_FONT = ROOT / "presets/vertical/default/fonts/TikTokSans-Black.ttf"


def local(job, name):
    """Media in plans stays within the job, even on Windows."""
    if not isinstance(name, str) or not name or ":" in name or "\\" in name:
        raise ValueError(f"Use a job-relative file with forward slashes: {name}")
    path = Path(name)
    if path.anchor or ".." in path.parts:
        raise ValueError(f"File outside job: {name}")
    p = job
    for part in path.parts:
        p = p/part
        if p.is_symlink() or getattr(p.lstat(), "st_file_attributes", 0) & 1024:
            raise ValueError(f"Linked media: {name}")
    if not p.is_file():
        raise ValueError(f"Expected file: {name}")
    return p


@lru_cache(maxsize=64)
def face(path, size):
    return ImageFont.truetype(str(path), size)


def width(f, text):
    l, _, r, _ = f.getbbox(text)
    return r-l


def wrap(groups, font, fps):
    """Fit whole words at one size. Never shrink a single line to rescue the plan."""
    out = []
    for index, g in enumerate(groups):
        words = g["words"]
        tokens = [w["w"] + w.get("end_punct", "") for w in words]
        if not tokens:
            continue
        starts = [g["s"]] + [w["s"] for w in words[1:]]
        end = groups[index+1]["s"] if index+1 < len(groups) else g.get("e", starts[-1]+1)
        frames = [round(t*fps) for t in starts+[end]]
        hot = bool(g.get("keyword") or g.get("accent"))
        # Find the fewest readable lines. Penalize flashes and isolated short words
        # so a greedy width split cannot strand the last syllable of a group.
        n = len(tokens)
        best = {n: (0., [])}
        for i in reversed(range(n)):
            options = []
            for j in range(i+1, n+1):
                text = " ".join(tokens[i:j])
                pixels = width(font, text)
                if pixels > MAX_WIDTH and j > i+1:
                    break
                seconds = (frames[j]-frames[i])/fps
                cost = 1 + .4*(1-pixels/MAX_WIDTH)**2 + 12*max(0, .32-seconds)
                if j == i+1 and len(text) <= 4:
                    cost += .5
                if j < n and tokens[j-1].replace(",", "").isdigit() and tokens[j].lower() in {
                        "dollars", "dollar", "percent", "million", "thousand", "billion"}:
                    cost += 2
                tail, cues = best[j]
                options.append((cost+tail, [[frames[i], text, hot]]+cues))
            best[i] = min(options, key=lambda item: item[0])
        out.extend(best[0][1])
    return out


@lru_cache(maxsize=48)
def caption(path, size, words, hot):
    f = face(path, size)
    l, t, r, b = f.getbbox(words, anchor="ls")
    if r-l > MAX_WIDTH or t < -102 or b > 40:
        raise ValueError(f"Split this caption at a spoken word boundary: {words!r}")
    layer = Image.new("L", (1080, 176))
    ImageDraw.Draw(layer).text((540-(r+l)/2, 107), words, font=f, fill=255, anchor="ls")
    box = layer.getbbox()
    if not box:
        raise ValueError("Empty caption")
    shift = round(540-(box[0]+box[2])/2)
    layer = Image.fromarray(np.roll(np.asarray(layer), shift, 1))
    result = Image.new("RGBA", layer.size)
    for blur, dy, amount in [(14, 5, .88), (5, 4, .95), (1.5, 2, .85)]:
        shade = Image.new("RGBA", layer.size)
        shade.putalpha(layer.filter(ImageFilter.GaussianBlur(blur)).point(lambda p: p*amount))
        result.alpha_composite(shade, (0, dy))
    ink = Image.new("RGBA", layer.size, COLOR if hot else "#ffffff")
    ink.putalpha(layer)
    result.alpha_composite(ink)
    arr = np.asarray(result)
    return arr[:, :, 2::-1].copy(), arr[:, :, 3].astype("float32")/255, np.asarray(layer) > 245


def card(panel, font):
    """Readable, left-aligned example or step on a centered screen."""
    im = Image.new("RGB", (WIDTH, HEIGHT), "#17181d")
    draw = ImageDraw.Draw(im)
    draw.line((48, 125, 832, 125), fill="#3b3c43", width=2)
    lines = [(panel["title"], 84, 45, WHITE), (panel["focus"], 228, 56, COLOR)]
    lines += [(s, 324+68*i, 50, WHITE) for i, s in enumerate(panel.get("lines", []))]
    for s, y, size, color in lines:
        f = face(font, size)
        if not isinstance(s, str) or not s.strip() or not s.isprintable() or width(f, s) > 770:
            raise ValueError(f"Shorten or split panel copy: {s!r}")
        draw.text((48, y), s, font=f, fill=color, anchor="ls")
    return cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)


def panel_frames(job, panel, fps, font):
    n = panel["end"]-panel["start"]
    if panel["kind"] == "card":
        pic = card(panel, font)
    else:
        path = local(job, panel["file"])
        fit = panel.get("fit", "contain")
        if panel["kind"] == "video":
            yield from decode(path, panel.get("offset", 0), n, fps, WIDTH, HEIGHT, fit)
            return
        with Image.open(path) as src:
            src = ImageOps.exif_transpose(src).convert("RGB")
            if fit == "contain":
                im = ImageOps.pad(src, (WIDTH, HEIGHT), Image.Resampling.LANCZOS, color="#17181d")
            else:
                im = ImageOps.fit(src, (WIDTH, HEIGHT), Image.Resampling.LANCZOS)
            pic = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
    for _ in range(n):
        yield pic


class Layout:
    def __init__(self, job, plan, font, size):
        self.font, self.size = font, size
        self.job, self.plan = job, plan
        self.current = self.previous = self.stream = None
        self.index = 0
        self.cap = -1
        a = Image.new("L", (WIDTH*3, HEIGHT*3))
        ImageDraw.Draw(a).rounded_rectangle((0, 0, a.width-1, a.height-1), radius=87, fill=255)
        a = a.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        matte = np.asarray(a)
        self.mask = matte.astype("float32")/255
        inner = cv2.erode(matte, np.ones((5, 5), np.uint8))
        self.rim = (matte-inner).astype("float32")*(.295/255)
        self.white = np.full((HEIGHT, WIDTH, 3), 255, np.uint8)
        shade = Image.new("L", (WIDTH+180, HEIGHT+180))
        shade.paste(a, (90, 107))
        shadow = np.asarray(shade.filter(ImageFilter.GaussianBlur(30)))
        self.shadow = np.repeat((1-.6*shadow/255).astype("float32")[:, :, None], 3, axis=2)
        amount = 1-.48*np.clip((np.arange(1920)-785)/790, 0, 1)**1.5
        self.fall = np.broadcast_to(amount[:, None, None], (1920,1080,3)).astype("float32")

    def composite(self, frame, n):
        cv2.multiply(frame, self.fall, dst=frame, dtype=cv2.CV_8U)
        panels, caps = self.plan["panels"], self.plan["captions"]
        if self.index < len(panels) and n >= panels[self.index]["start"]:
            p = panels[self.index]
            if n == p["start"]:
                self.stream = panel_frames(self.job, p, self.plan["fps"], self.font)
                self.previous = self.current if self.index and panels[self.index-1]["end"] == n else None
            pic = next(self.stream).copy()
            if self.previous is not None:
                u = float(ease((n-p["start"]+1)/(.208*self.plan["fps"])))
                if u < 1:
                    pic = cv2.addWeighted(self.previous, 1-u, pic, u, 0)
            self.current = pic
            roi = frame[Y-90:Y+HEIGHT+90, X-90:X+WIDTH+90]
            cv2.multiply(roi, self.shadow, dst=roi, dtype=cv2.CV_8U)
            pane = frame[Y:Y+HEIGHT, X:X+WIDTH]
            pic = cv2.blendLinear(self.white, pic, self.rim, 1-self.rim)
            cv2.blendLinear(pic, pane, self.mask, 1-self.mask, dst=pane)
            if n+1 == p["end"]:
                if next(self.stream, None) is not None:
                    raise ValueError("Unexpected extra panel frames")
                self.index += 1
        if self.cap+1 < len(caps) and n == caps[self.cap+1][0]:
            self.cap += 1
        if self.cap >= 0:
            _, text, hot = caps[self.cap]
            if text:
                ink, alpha, _ = caption(self.font, self.size, text, hot)
                row = frame[BASELINE-107:BASELINE+69]
                cv2.blendLinear(ink, row, alpha, 1-alpha, dst=row)
        return frame
