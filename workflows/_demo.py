"""Four-second synthetic sunset. Every frame is generated locally without a media library."""
import math
import subprocess

import cv2
import numpy as np


def sunset():
    """Draw a moving camera over an illustrated landscape with depth-dependent parallax."""
    rng = np.random.default_rng(27)
    w, h = 540, 960
    sky = np.empty((h, w, 3), dtype=np.uint8)
    for i, colors in enumerate(((23, 93, 239, 255, 255), (22, 66, 112, 176, 189), (67, 165, 139, 106, 116))):
        sky[:, :, i] = np.interp(np.arange(h), [0, 153, 303, 420, h], colors)[:, None]
    stars = rng.integers([0, 4], [w, 240], (78, 2))
    terrain = []
    for base, speed, color, amplitude in [
        (360, 15, (181, 87, 145), 62), (407, 31, (113, 66, 138), 94),
        (449, 52, (64, 50, 111), 106), (491, 85, (34, 30, 77), 113),
    ]:
        x = np.arange(w+speed+2)
        ridge = np.full_like(x, base, dtype=float)
        for interval, weight in [(110, .7), (50, .26), (17, .12), (5, .05), (1, .02)]:
            knots = np.arange(0, len(x)+interval, interval)
            ridge += np.interp(x, knots, rng.uniform(-1, 1, len(knots)))*amplitude*weight
        terrain.append((ridge.astype(np.int32), speed, color))
    water_y = np.arange(h-515)
    ripples = rng.uniform(-1, 1, len(water_y))
    for n in range(96):
        t = n/96
        im = sky.copy()
        for i, (x, y) in enumerate(stars):
            glow = round(170+55*math.sin(2*math.pi*t+i))
            cv2.circle(im, (int(x), int(y)), int(i % 9 == 0), (glow, glow, 230), -1, cv2.LINE_AA)
        sun = (round(309-14*t), round(244+30*t))
        for radius, color in [(112, (255, 158, 114)), (97, (255, 182, 122)), (82, (255, 238, 158))]:
            cv2.circle(im, sun, radius, color, -1, cv2.LINE_AA)
        for i in range(3):
            x = round(93+33*i+58*t)
            y = round(201-10*i+5*math.sin(t*5+i))
            wing = round(5*math.sin(11*t+i))
            cv2.polylines(im, [np.array([(x-9,y-wing), (x,y+2), (x+9,y-wing)])],
                          False, (45, 29, 85), 2, cv2.LINE_AA)
        for ridge, speed, color in terrain:
            start = round(speed*t)
            edge = np.column_stack([np.arange(w), ridge[start:start+w]])
            cv2.fillPoly(im, [np.vstack([edge, [w-1, 515], [0, 515]]).astype(np.int32)], color, cv2.LINE_AA)
        # Reflect the sky in the lake. Offset individual scanlines like small waves.
        rows = 514-water_y
        cols = np.arange(w)[None, :]+np.rint((water_y[:, None]/32+2)*np.sin(
            ripples[:, None]*32+water_y[:, None]*.07-11*t)).astype(int)
        im[515:] = im[rows[:, None], cols % w]*np.array([.72, .73, .94])
        yield im


def make_source(path):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "540x960", "-r", "24", "-i", "pipe:0", "-f", "lavfi", "-i",
           "aevalsrc=0.07*sin(2*PI*(180+30*t)*t):s=48000", "-t", "4", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for frame in sunset():
                proc.stdin.write(frame.data)
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Could not encode the demo. Run uv run vibe.py doctor")
