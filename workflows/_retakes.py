"""Surface short false starts even when ASR merges the two utterances into one word."""
from difflib import SequenceMatcher
import subprocess

import numpy as np


def head_echo(samples):
    """Find a second onset with a similar spectrum in the first second of a take (16 kHz mono)."""
    if len(samples) < 11000:
        return 0.0, 0.0
    blocks = np.lib.stride_tricks.sliding_window_view(samples[:17600], 400)[::160]
    power = np.abs(np.fft.rfft(blocks*np.hanning(400)))**2
    # Summarize in 16 bands using closer spacing at speech frequencies.
    bands = np.add.reduceat(power, [2,5,8,11,14,18,22,27,33,40,49,60,74,91,112,144], axis=1)
    db = 10*np.log10(bands+1e-10)
    level = 10*np.log10(power.sum(axis=1)+1e-10)
    if level.max()-level.min() < 12:
        return 0.0, 0.0
    features = np.maximum(db, np.max(db)-48)
    features -= features.mean(axis=0)
    start = int(np.argmax(level > level.max()-23))
    best = (0.0, 0.0)
    for shift in range(23, min(76,len(level)-start-20)):
        j = start + shift
        if level[j-10:j+1].min() > level.max()-17:
            continue
        a,b = features[start:start+20],features[j:j+20]
        score = np.sum(a*b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9)
        best = max(best, (float(score),shift/100))
    return best


def retake_candidates(movie, keeps, clips):
    buf = subprocess.check_output(["ffmpeg","-loglevel","error","-i",str(movie),"-vn","-ac","1",
                                   "-ar","16000","-f","f32le","pipe:1"])
    audio = np.frombuffer(buf,"<f4")
    t, findings = 0., []
    for i,k in enumerate(keeps):
        duration = k["out"]-k["in"]
        if duration < .4 and i+1 < len(keeps):
            findings.append((t, "isolated fragment before a cut"))
        score, delta = head_echo(audio[round(16000*t):round(16000*(t+min(duration,1.1)))])
        if score > .85:
            findings.append((t, f"similar speech onset again after {delta:.2f}s"))
        if 0 < i < len(clips):
            a,b = clips[i-1][-10:],clips[i][:10]
            m = SequenceMatcher(None, a, b, autojunk=False).find_longest_match()
            if m.size >= 4 and m.size >= min(len(a),len(b))*.65:
                findings.append((t, "adjacent takes share " + " ".join(b[m.b:m.b+m.size])))
        t += duration+k.get("hold",0)
    return findings
