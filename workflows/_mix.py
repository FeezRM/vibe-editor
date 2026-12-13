"""Build the reference voice from the same frame counts as the picture."""
import subprocess as sp

import numpy as np
from scipy.ndimage import uniform_filter1d

from _layout import local

RATE = 48000


def samples(path, start, n, *, loop=False):
    cmd = ["ffmpeg", "-nostdin", "-v", "error"]
    if loop:
        cmd += ["-stream_loop", "-1"]
    cmd += ["-ss", str(start), "-i", str(path), "-vn", "-t", str(n/RATE),
            "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"]
    return np.frombuffer(sp.check_output(cmd), "<f4")[:n].copy()


def soften(x):
    k = min(240, len(x)//2)
    if k:
        edge = np.linspace(0, 1, k)
        x[:k] *= edge
        x[-k:] *= edge[::-1]
    return x


def mix(job, plan, work):
    step = RATE//plan["fps"]
    src = local(job, plan["source"])
    parts = []
    for start, frames in plan["shots"]:
        n = frames*step
        x = samples(src, start, n)
        if len(x) < n-step:
            raise ValueError(f"Missing speech audio near {start}s")
        parts.append(np.pad(soften(x), (0, n-len(x))))
    voice = np.concatenate(parts)
    rms = np.sqrt(np.mean(voice**2))
    if not np.isfinite(rms) or rms < .0005:
        raise ValueError("No usable voice track")
    spec = plan.get("audio", {})
    if "mix" in spec:
        return voice, local(job, spec["mix"])

    # Keep the voice present. Measure the programme, then limit after mixing.
    y = voice * (.19/rms)
    if "music" in spec:
        bed = samples(local(job, spec["music"]), 0, len(y), loop=True)
        level = uniform_filter1d(abs(y), RATE//5)
        duck = 1-.6*np.clip(level/.05, 0, 1)
        y += soften(bed) * (.036/max(.001, np.sqrt(np.mean(bed**2)))) * duck
    for hit in spec.get("effects", []):
        at = step*hit["frame"]
        sample = soften(samples(local(job, hit["file"]), 0, min(len(y)-at, RATE*2)))
        y[at:at+len(sample)] += sample*(.12/max(.001, np.max(abs(sample))))
    dest = work/"mix.m4a"
    sp.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-",
            "-af", "alimiter=limit=0.84:level=false:latency=true", "-c:a", "aac", "-b:a", "192k",
            str(dest)], input=y.astype("<f4").tobytes(), check=True)
    return voice, dest
