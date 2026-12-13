"""One camera track in programme time, independent of typography and illustrative inserts."""
import hashlib
import subprocess
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "vendor/models/face_detection_yunet_2023mar.onnx"
MODEL_SHA = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"


def detector():
    if not MODEL.is_file() or hashlib.sha256(MODEL.read_bytes()).hexdigest() != MODEL_SHA:
        raise ValueError("Missing or invalid YuNet weights. Run python vibe.py doctor --fetch-model")
    return cv2.FaceDetectorYN.create(str(MODEL), "", (432, 768), .72, .3, 200)


def decode(path, start, count, fps, w, h, fit="cover"):
    # Match on both passes. FFmpeg applies the source rotation before scale.
    size = "increase" if fit == "cover" else "decrease"
    crop = f"crop={w}:{h}" if fit == "cover" else f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x17181d"
    vf = (f"fps={fps},scale={w}:{h}:flags=lanczos:out_range=full:force_original_aspect_ratio={size},"
          f"{crop},setsar=1,format=bgr24,tpad=stop_mode=clone:stop=1")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-threads", "4", "-ss", str(start),
           "-i", str(path), "-an", "-vf", vf, "-frames:v", str(count), "-f", "rawvideo", "-"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as p:
        try:
            for i in range(count):
                buf = p.stdout.read(w*h*3)
                if len(buf) != w*h*3:
                    raise ValueError(f"{path.name} ended after {i}/{count} frames at {start}s")
                yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
            if p.wait():
                raise ValueError(f"Decode failed for {path.name}")
        finally:
            if p.poll() is None:
                p.kill()


def eyes(net, frame):
    faces = net.detect(frame)[1]
    if faces is None:
        return [np.nan]*3
    f = max(faces, key=lambda row: row[2]*row[-1])
    return [(f[4]+f[6])/2, (f[5]+f[7])/2, np.hypot(f[4]-f[6], f[5]-f[7])]


def ease(t):
    t = np.clip(t, 0., 1.)
    return t**3*(10-15*t+6*t*t)


def follow(points, fps):
    """Smooth within takes. Preserve nods and reduce entry and exit jumps."""
    valid = np.isfinite(points[:, 0])
    if valid.mean() < .55:
        raise ValueError("Too few eye detections. Check the take or choose locked framing.")
    t = np.arange(len(points))
    p = np.column_stack([np.interp(t, t[valid], axis[valid]) for axis in points.T[:2]])
    # Finite Gaussian kernel keeps memory linear even on uncut takes.
    x = np.arange(-round(1.75*fps), round(1.75*fps)+1)
    weights = np.exp(-.5*(x/(.4375*fps))**2)
    def smooth(v):
        return np.convolve(np.pad(v, len(x)//2), weights, "valid")
    sm = np.column_stack([smooth(col) for col in p.T])/smooth(np.ones(len(p)))[:, None]
    sm = .8*sm+.2*np.median(p, axis=0)
    for j in (0, -1):
        end = max(1, min(.8333*fps, len(t)-1))
        sm += .80*np.outer(1-ease(abs(t-t[j])/end), p[j]-sm[j])
    return sm


def lens(count, fps, base, beats):
    """Constrained speed and acceleration. A push never resets at a shot boundary."""
    t = np.arange(count)/fps
    z = np.full(count, float(base))
    for beat in beats:
        dt = t-beat/fps
        z += .065*(ease((dt+2.35)/2.35)-ease((dt-.4)/2.6))
    return z


def camera(source, plan, warnings):
    fps, shots = plan["fps"], plan["shots"]
    total = sum(n for _, n in shots)
    if plan["camera"] == "locked":
        return np.tile([1., 0., 0.], (total, 1))
    net = detector()
    tracks, spans = [], []
    for offset, count in shots:
        pts = np.array([eyes(net, im) for im in decode(source, offset, count, fps, 432, 768)])
        tracks.append(follow(pts, fps))
        spans.append(pts[:, 2])
        if not np.isfinite(pts).all():
            warnings.append(f"Interpolated missing eye positions at source {offset}s")
    # Match the reference face size on wide takes. Do not magnify a close-up further.
    base = float(np.clip(56/np.nanmedian(np.concatenate(spans)), 1., 1.55))
    z = lens(total, fps, base, plan.get("emphasis", []))
    xy = np.vstack(tracks)*2.5*z[:, None]
    desired = np.array([540, 505])-xy
    bounds = (1-z[:, None])*[1080, 1920]
    actual = np.clip(desired, bounds, 0)
    if np.max(abs(desired-actual)) > 65:
        warnings.append("Source bounds limit centering. Check headroom and the caption line.")
    return np.column_stack([z, actual])


def reframe(frame, position):
    z, x, y = position
    matrix = np.array([[z/1.5, 0., x], [0., z/1.5, y]])
    return cv2.warpAffine(frame, matrix, (1080, 1920), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)
