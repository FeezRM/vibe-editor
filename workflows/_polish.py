"""Frame-based, reproducible portrait edit. No model or network calls during render."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile

import cv2
import numpy as np

from _layout import DEFAULT_FONT, Layout, caption, card, face, local, panel_frames, wrap
from _lib import ffprobe
from _mix import mix
from _motion import camera, decode, detector, eyes, reframe
from _render_check import check_render


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def keys(obj, required, optional=""):
    require(isinstance(obj, dict), "Expected a JSON object")
    missing = set(required.split()) - obj.keys()
    extra = obj.keys() - set((required+" "+optional).split())
    require(not missing and not extra, f"Missing fields {sorted(missing)}, unknown fields {sorted(extra)}")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf8")


def from_cut(job):
    cut = read(job/"cuts.json")
    caps = read(job/"captions.json")
    fps = int(cut["fps"])
    require(fps == cut["fps"], "Use integer timeline fps")
    shots = []
    for k in cut["keep"]:
        require(not k.get("hold"), "Frozen holds need the classic renderer")
        shots.append([k["in"], max(1, round((k["out"]-k["in"])*fps))])
    require(abs(caps["duration"]*fps-sum(n for _, n in shots)) <= 1,
            "Caption duration differs from cut. Rebuild captions.")
    plan = dict(version=1, source=cut["source"], fps=fps, camera="track", shots=shots,
                emphasis=[], captions=wrap(caps["groups"], face(DEFAULT_FONT, 88), fps), panels=[])
    path = job/"vibe.json"
    if path.exists():
        if read(path) == plan:
            return path
        path = job/"vibe.next.json"
    write(path, plan)
    return path


def seconds(v):
    return type(v) in (int, float) and 0 <= v < float("inf")


def validate(job, plan):
    keys(plan, "version source fps camera shots captions panels", "font font_size emphasis audio")
    fps = plan["fps"]
    require(type(plan["version"]) is int and plan["version"] == 1, "Expected plan version 1")
    require(type(fps) is int and fps in (24, 25, 30, 60), "fps must be 24, 25, 30 or 60")
    require(plan["camera"] in ("locked", "track"), "Choose locked or track")
    if plan["camera"] == "track":
        detector()
    for field in ("shots", "captions", "panels", "emphasis"):
        require(isinstance(plan.get(field, []), list), f"{field} must be a list")
    info = ffprobe(local(job, plan["source"]))
    require(info["has_audio"] and info["width"], "Source must have picture and sound")
    total = 0
    for offset, length in plan["shots"]:
        require(seconds(offset) and type(length) is int and length > 0, "Invalid shot")
        require(offset+length/fps <= info["duration"]+.5/fps, f"Shot past end near {offset}s")
        total += length
    require(total and plan["captions"], "Supply shots and timed captions")
    prev = -5*fps
    for beat in plan.get("emphasis", []):
        require(plan["camera"] == "track" and type(beat) is int and 0 <= beat < total
                and beat-prev >= 5*fps, "Emphasis requires tracking and beats at least five seconds apart")
        prev = beat
    font = local(job, plan["font"]) if "font" in plan else DEFAULT_FONT
    size = plan.get("font_size", 88)
    require(type(size) is int and 72 <= size <= 96, "Use one 72–96 px caption size")
    face(font, size)
    prev = -1
    visible = False
    warnings = []
    for frame, text, hot in plan["captions"]:
        require(type(frame) is int and prev < frame < total, "Caption frames must increase inside the cut")
        require(type(text) is str and text == text.strip() and text.isprintable() and type(hot) is bool,
                "Caption needs plain text and a boolean accent")
        if prev >= 0 and frame-prev < .2*fps:
            warnings.append(f"Short cue at frame {prev}")
        if text:
            caption(font, size, text, hot)
            visible = True
        prev = frame
    require(visible, "Supply visible captions")
    prev = 0
    if not plan["panels"]:
        warnings.append("No visual examples. Check whether the claims need evidence.")
    for p in plan["panels"]:
        kind = p["kind"]
        require(type(p["start"]) is int and type(p["end"]) is int
                and prev <= p["start"] < p["end"] <= total, "Overlapping or out-of-range panel")
        prev = p["end"]
        if kind == "card":
            keys(p, "start end kind title focus", "lines")
            require(isinstance(p.get("lines", []), list) and len(p.get("lines", [])) <= 2,
                    "Use up to two detail lines")
            card(p, font)
        else:
            require(kind in ("image", "video"), "Unknown panel kind")
            keys(p, "start end kind file", "fit offset" if kind == "video" else "fit")
            require(p.get("fit", "contain") in ("contain", "cover"), "Unknown fit")
            if kind == "video":
                media = ffprobe(local(job, p["file"]))
                at = p.get("offset", 0)
                require(media["width"] and seconds(at) and at+(prev-p["start"])/fps <= media["duration"]+.5/fps,
                        f"Insert too short or invalid offset at frame {p['start']}")
            else:
                next(panel_frames(job, p, fps, font))
    audio = plan.get("audio", {})
    keys(audio, "", "mix" if "mix" in audio else "music effects")
    for key in ("mix", "music"):
        if key in audio:
            file = local(job, audio[key])
            a = json.loads(sp.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0",
                           "-show_streams", "-of", "json", str(file)]))["streams"]
            require(a, f"Missing audio in {key}")
            if key == "mix":
                require(a[0]["codec_name"] == "aac" and abs(float(a[0]["duration"])*fps-total) <= 1,
                        "Approved mix must be duration-matched AAC")
    require(isinstance(audio.get("effects", []), list), "Use a list of effects")
    for hit in audio.get("effects", []):
        keys(hit, "frame file")
        require(type(hit["frame"]) is int and 0 <= hit["frame"] < total, "Invalid effect frame")
        local(job, hit["file"])
    return total, font, size, warnings


def audit(movie, plan, total, font, size, voice):
    fps = plan["fps"]
    report = check_render(movie, total, fps, voice)
    net = detector() if plan["camera"] == "track" else None
    seen, coverage = [], []
    caps = iter(plan["captions"])
    cue, mask = next(caps), None
    for n, frame in enumerate(decode(movie, 0, total, fps, 1080, 1920)):
        if net is not None:
            seen.append(eyes(net, cv2.resize(frame, (432, 768), interpolation=cv2.INTER_AREA)))
        if cue and n == cue[0]:
            mask = caption(font, size, *cue[1:])[2] if cue[1] else None
            cue = next(caps, None)
        if mask is not None:
            fraction = float(np.mean(frame[831:1007, :, 1][mask] > 155))
            if fraction < .95:
                report["errors"].append(f"Missing caption ink at frame {n}")
            coverage.append(fraction)
    report["minimum_caption_coverage"] = min(coverage)
    if seen:
        pos = np.array(seen)[:, :2]*2.5
        valid = pos[np.isfinite(pos[:, 0])]
        report["tracked_frames"] = len(valid)
        if len(valid) < .55*total:
            report["errors"].append("Too few detections in final picture")
        if len(valid):
            boundaries = np.cumsum([0]+[length for _, length in plan["shots"]])
            medians = [float(np.nanmedian(pos[a:b, 1])) for a, b in zip(boundaries, boundaries[1:])
                       if np.isfinite(pos[a:b, 1]).any()]
            report["shot_eyeline_span_px"] = round(float(np.ptp(medians)), 1)
            if len(medians) != len(plan["shots"]) or report["shot_eyeline_span_px"] > 40:
                report["warnings"].append("Inspect eyeline changes between takes")
            span = np.ptp(np.percentile(valid, [5, 95], axis=0), axis=0)
            report["eye_span_p05_p95_px"] = span.tolist()
            report["median_eyes_px"] = np.median(valid, axis=0).tolist()
            if max(span) > 75 or max(abs(np.median(valid, axis=0)-[540, 505])) > 65:
                report["warnings"].append("Check subject placement and motion during playback")
    return report


def render(job, plan, name):
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name), "Use a simple variant name")
    variants = job/"variants"
    variants.mkdir(exist_ok=True)
    require(not variants.is_symlink() and not getattr(variants.lstat(), "st_file_attributes", 0) & 1024,
            "Use a local variants directory")
    dest = variants/name
    require(not dest.exists(), f"Variant {name} exists. Choose another --name.")
    total, font, size, warnings = validate(job, plan)
    source = local(job, plan["source"])
    fps = plan["fps"]
    print(f"Planning camera for {total} frames", flush=True)
    track = camera(source, plan, warnings)
    layout = Layout(job, plan, font, size)
    with tempfile.TemporaryDirectory(dir=variants) as temp:
        work = Path(temp)
        output = work/name
        output.mkdir()
        movie = output/f"{job.name}.{name}.mp4"
        voice, audio = mix(job, plan, work)
        cmd = ["ffmpeg", "-loglevel", "error", "-nostdin", "-f", "rawvideo", "-pix_fmt", "bgr24",
               "-s", "1080x1920", "-r", str(fps), "-i", "pipe:0", "-i", str(audio), "-map", "0:v:0",
               "-map", "1:a:0", "-map_metadata", "-1", "-map_chapters", "-1", "-c:a", "copy",
               "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
               "-preset", "fast", "-crf", "15", "-threads", "6", "-colorspace", "bt709",
               "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(movie)]
        n = 0
        with sp.Popen(cmd, stdin=sp.PIPE) as proc:
            try:
                for start, count in plan["shots"]:
                    for im in decode(source, start, count, fps, 1620, 2880):
                        proc.stdin.write(layout.composite(reframe(im, track[n]), n).data)
                        n += 1
                    print(f"Encoded {n}/{total}", flush=True)
            finally:
                proc.stdin.close()
            require(proc.wait() == 0, "Video encoding failed")
        report = audit(movie, plan, total, font, size, voice)
        require(not report["errors"], "Export failed QC: "+" / ".join(report["errors"][:6]))
        report["warnings"] += warnings
        report["font_sha256"] = sha256(font)
        report["zoom_range"] = [track[:, 0].min(), track[:, 0].max()]
        report["max_scale_step"] = float(np.max(np.abs(np.diff(track[:, 0])), initial=0))
        files = [plan["source"]] + [p["file"] for p in plan["panels"] if "file" in p]
        spec = plan.get("audio", {})
        files += [spec[k] for k in ("music", "mix") if k in spec]
        files += [e["file"] for e in spec.get("effects", [])]
        report["inputs"] = {f: sha256(local(job, f)) for f in sorted(set(files))}
        report["movie_sha256"] = sha256(movie)
        write(output/"vibe.json", plan)
        write(output/"review.json", report)
        os.rename(output, dest)
        print("Review warnings:", report["warnings"])
        return dest/movie.name
