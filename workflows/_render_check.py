"""Decode a completed export and compare its timing with the planned voice and frame sequence."""
import json
import re
import subprocess


def inspect_video(movie, frames, fps):
    probe = subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
                                     "stream=width,height,duration,nb_frames","-of","json",str(movie)])
    v = json.loads(probe)["streams"][0]
    errors, warnings = [], []
    if (v["width"], v["height"]) != (1080,1920):
        errors.append("Wrong canvas")
    if abs(float(v["duration"])*fps-frames) > .5 or int(v.get("nb_frames",-1)) != frames:
        errors.append(f"Expected {frames} frames, found {v}")
    cmd = ["ffmpeg","-nostdin","-hide_banner","-xerror","-i",str(movie),
           "-vf","scale=270:480,blackdetect=d=0.12:pix_th=0.04,freezedetect=n=-54dB:d=1.25",
           "-af","silencedetect=n=-48dB:d=0.35,ebur128=peak=true","-f","null","-"]
    log = subprocess.run(cmd, check=True, stderr=subprocess.PIPE).stderr.decode(errors="replace")
    for needle, target in [("black_start:",errors),("freeze_start:",warnings),("silence_start:",warnings)]:
        target.extend(re.findall(needle+r"\s*[\d.]+",log))
    summary = log.split("Summary:")[-1]
    loudness = float(re.search(r"I:\s+([-\d.inf]+) LUFS",summary)[1])
    peak = float(re.search(r"Peak:\s+([-\d.inf]+) dBFS",summary)[1])
    if not -17 <= loudness <= -10:
        warnings.append("Check mixed loudness")
    if peak >= 0:
        errors.append("True peak at or above full scale")
    return dict(video=v, lufs=loudness, true_peak=peak, errors=errors, warnings=warnings)


def check_render(movie, frames, fps, voice):
    import numpy as np
    from scipy.signal import correlate, resample_poly

    report = inspect_video(movie, frames, fps)
    audio = subprocess.check_output(["ffmpeg","-loglevel","error","-i",str(movie),"-vn","-ac","1",
                                     "-ar","8000","-f","f32le","pipe:1"])
    decoded = np.frombuffer(audio, "<f4")
    ref = resample_poly(voice, 1, 6)
    if abs(len(ref)-len(decoded)) > 8000/fps:
        report["errors"].append("Audio duration differs from voice by over one frame")
    report["audio_offsets_ms"] = []
    for n in range(0,min(len(ref),len(decoded))-2400,8000):
        x, y = ref[n:n+8000], decoded[n:n+8000]
        if np.std(x) < .0005:
            continue
        c = correlate(y,x,method="fft")
        k = int(np.argmax(c))
        ms = (k-len(x)+1)/8
        report["audio_offsets_ms"].append(ms)
        if abs(ms) > 1000/fps or c[k] < .15*np.linalg.norm(x)*np.linalg.norm(y):
            report["errors"].append(f"Voice mismatch at {n/8000:.1f}s, offset {ms:.1f}ms")
    return report
