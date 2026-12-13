#!/usr/bin/env python3
"""Portable vertical editing workflow. Run from the repository root."""
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/"workflows"))


def doctor(fetch):
    for cmd in ("ffmpeg", "ffprobe"):
        if not shutil.which(cmd):
            raise ValueError(f"Install {cmd} and add it to PATH")
    if b"libx264 " not in sp.check_output(["ffmpeg", "-hide_banner", "-encoders"]):
        raise ValueError("Install FFmpeg with libx264")
    from _motion import MODEL, MODEL_SHA, detector
    from _layout import DEFAULT_FONT, face
    import scipy.signal
    face(DEFAULT_FONT, 88)
    print("Renderer ready. Python", sys.version.split()[0], "FFmpeg, FFprobe, libx264, fonts and imports OK.")
    if fetch:
        import hashlib
        import urllib.request
        url = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/"+MODEL.name
        with urllib.request.urlopen(url, timeout=45) as response:
            data = response.read(1024*1024)
        if hashlib.sha256(data).hexdigest() != MODEL_SHA:
            raise ValueError("YuNet checksum mismatch. Existing weights left untouched.")
        MODEL.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=MODEL.parent) as d:
            path = Path(d)/MODEL.name
            path.write_bytes(data)
            path.replace(MODEL)
    if MODEL.exists():
        detector()
        print("Tracked camera ready.")
    else:
        print("Locked camera only. For tracking run python vibe.py doctor --fetch-model")
    print("WhisperX package:", "found" if importlib.util.find_spec("whisperx") else
          "optional, install requirements-transcribe.txt for raw footage")


def prepare(job, rough, refresh):
    if not importlib.util.find_spec("whisperx") or not importlib.util.find_spec("faster_whisper"):
        raise ValueError("Activate .venv-whisperx and install requirements-transcribe.txt first")
    def run(node, *flags):
        path = ROOT/("lanes/ffmpeg" if node == "assemble" else "workflows")/(node+".py")
        sp.run([sys.executable, str(path), str(job), *flags], check=True, cwd=ROOT,
               env=dict(os.environ, PYTHONUTF8="1"))
    run("transcribe", "--engine", "whisperx", *(["--force"] if refresh else []))
    run("validate-transcript")
    run("rough-cut", "--review")
    if rough:
        print("Read review/takes.md and listen to the proposed cuts. Save decisions in cuts.overrides.json.")
        return
    run("validate-edl")
    run("assemble", "--stage", "spine", "--quiet")
    run("check-joins")
    run("transcribe", "--engine", "whisperx", "--spine", "--force")
    run("verify-cut")
    run("plan-captions")
    from _polish import from_cut
    print("Review cut-script.md and edit", from_cut(job))


def demo(job):
    from _polish import write
    job.mkdir(parents=True, exist_ok=False)
    sp.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=360x640:rate=24",
            "-f", "lavfi", "-i", "aevalsrc=0.1*sin(2*PI*(180+30*t)*t):s=48000",
            "-t", "4", "-c:v", "libx264", "-c:a", "aac", str(job/"demo.mp4")], check=True)
    plan = dict(version=1, source="demo.mp4", fps=24, camera="locked", shots=[[0, 48], [2, 48]],
                captions=[[0, "Start here", False], [24, "One baseline", True],
                          [48, "Same position", False], [72, "New example", True]],
                panels=[dict(kind="card", start=0, end=48, title="Layout test",
                             focus="Fixed window", lines=["Watch the edges."]),
                        dict(kind="video", start=48, end=96, file="demo.mp4", offset=1, fit="cover")])
    write(job/"vibe.json", plan)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    sub.add_parser("doctor", help="Check prerequisites").add_argument("--fetch-model", action="store_true")
    sub.add_parser("demo", help="Create and render a synthetic project").add_argument(
        "job", type=Path, nargs="?", default=ROOT/"projects/vibe-demo")
    for name, help_text in [("prepare", "Raw job to reviewed cut and caption draft"),
                            ("plan", "Import cuts.json and captions.json"),
                            ("check", "Validate vibe.json and its assets"),
                            ("render", "Encode, verify and save a new variant")]:
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("job", type=Path)
        if name == "render":
            cmd.add_argument("--name", required=True)
        if name == "prepare":
            cmd.add_argument("--rough-only", action="store_true")
            cmd.add_argument("--refresh", action="store_true", help="Re-transcribe raw after a correction")
    args = cli.parse_args()
    if args.action == "doctor":
        return doctor(args.fetch_model)
    job = args.job.resolve()
    if args.action == "prepare":
        return prepare(job, args.rough_only, args.refresh)
    from _polish import from_cut, read, render, validate
    if args.action == "plan":
        print(from_cut(job))
        return
    if args.action == "demo":
        demo(job)
    plan = read(job/"vibe.json")
    if args.action == "check":
        total, font, size, warnings = validate(job, plan)
        print(total, "frames,", font.name, size, "px. Review warnings:", warnings)
        return
    print("Play and review:", render(job, plan, getattr(args, "name", "demo")))


if __name__ == "__main__":
    try:
        main()
    except ModuleNotFoundError as e:
        sys.exit(f"{e}. Activate Python 3.11 and install requirements.txt")
    except (ValueError, RuntimeError, OSError, KeyError, TypeError, IndexError, sp.CalledProcessError) as e:
        sys.exit(f"vibe: {e}")
