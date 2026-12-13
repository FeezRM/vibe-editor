#!/usr/bin/env python3
"""Gate — the cut says each line once. Two checks, and only the first can fail the gate:

1. SAID TWICE (fails). Every kept clip is transcribed on its own (faster-whisper, cached in transcript/clips/) and
   the clips are read against each other: the same words on both sides of a join, the head of a clip already said at
   the tail of the one before (a retake left in), or a phrase restarted inside a clip. A whole-spine transcript smooths
   these over even when the listener clearly hears both takes.
   A repeat that is meant ("never ever | ever") goes in cuts.overrides.json → {"said_twice_ok": ["ever"]}.

2. RAW vs SPINE (advisory). The words the raw transcript places inside the keeps against what the spine says. On a
   multi-take raw WhisperX can merge or mis-time retakes. This prints what differs and
   writes review/cut-script.md (the cut, clip by clip, as heard) for the editor to read: a clipped sentence is a
   reading judgement, and the audio edges are already gated by validate-edl and check-joins.

Usage: python workflows/verify-cut.py <job> [--model small.en]
"""
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import json

from _lib import Job, preset_file  # noqa: E402
from _retakes import retake_candidates

import argparse

ap = argparse.ArgumentParser()
ap.add_argument("job")
ap.add_argument("--model", default="small.en")
args = ap.parse_args()
if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.model):
    sys.exit("Use a faster-whisper model name.")
job = Job(args.job)
cfg = job.numbers["cut"]
cuts = job.read_json("cuts.json")
raw = job.read_json("transcript", "words.json")
spine = job.read_json("transcript", "spine-words.json")


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("-", " ").replace(" ", ""))


want = [w for w in raw if any(k["in"] - 0.03 <= w["s"] and w["e"] <= k["out"] + 0.03 for k in cuts["keep"])]
a, b = [norm(w["w"]) for w in want], [norm(w["w"]) for w in spine]
# the spine transcript gets transcript-corrections.json (a phrase merges into one token); a raw transcript made before a
# correction was added does not — fold the same phrases on the raw side or a correction reads as missing words
corr_path = preset_file(job.state.get("preset", "vertical/default"), "transcript-corrections.json")
corrections = json.loads(corr_path.read_text(encoding="utf-8")) if corr_path.exists() else {}
if job.p("transcript-corrections.json").exists():
    corrections.update(job.read_json("transcript-corrections.json"))
for phrase, repl in sorted(corrections.items(),
                           key=lambda kv: -len(kv[0].split())):
    toks, n = [norm(t) for t in phrase.split()], len(phrase.split())
    i = 0
    while i <= len(a) - n:
        if a[i:i + n] == toks and n > 1:
            a[i:i + n], want[i:i + n] = [norm(repl)], [dict(want[i], w=repl, e=want[i + n - 1]["e"])]
        i += 1
run = cfg.get("coverage_max_run", 2)
problems = []
for op, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
    if op in ("delete", "replace") and i2 - i1 >= run and (op == "delete" or (i2 - i1) - (j2 - j1) >= run or j2 - j1 == 0
                                                          or SequenceMatcher(None, a[i1:i2], b[j1:j2]).ratio() < 0.5):
        problems.append(f"missing  @ {want[i1]['s']:.2f}s (source): '{' '.join(w['w'] for w in want[i1:i2])}'")
    if op in ("insert", "replace") and j2 - j1 >= run and (op == "insert" or (j2 - j1) - (i2 - i1) >= run
                                                          or SequenceMatcher(None, a[i1:i2], b[j1:j2]).ratio() < 0.5):
        problems.append(f"extra    @ {spine[j1]['s']:.2f}s (timeline): '{' '.join(w['w'] for w in spine[j1:j2])}'")
ratio = SequenceMatcher(None, a, b, autojunk=False).ratio()

# ---- 1. said twice: each clip heard on its own ---------------------------------------------------------------------
clip_dir, cache = job.p("preview", "clips"), job.p("transcript", "clips")
listing = clip_dir / "concat.txt"
files = []
if listing.exists():
    for line in listing.read_text(encoding="utf8").splitlines():
        name = Path(line.removeprefix("file '").removesuffix("'")).name
        if not re.fullmatch(r"c\d+-[0-9a-f]+\.mkv", name) or not (clip_dir / name).is_file():
            sys.exit("Invalid or missing clip. Rebuild the spine.")
        files.append(clip_dir / name)
clips, doubles = [], []
if len(files) != len(cuts["keep"]):
    job.gate("cut_coverage", "fail")
    sys.exit(f"Expected {len(cuts['keep'])} active clips, found {len(files)}. Rebuild the spine.")
else:
    cache.mkdir(parents=True, exist_ok=True)
    model = None
    for f in files:
        cj = cache / (f.stem.split("-", 1)[1] + f".{args.model}.json")
        if not cj.exists():
            if model is None:
                from faster_whisper import WhisperModel
                model = WhisperModel(args.model, device="cpu", compute_type="int8")
            segs, _ = model.transcribe(str(f), language="en", word_timestamps=True, condition_on_previous_text=False,
                                       vad_filter=False, beam_size=5)
            cj.write_text(json.dumps([{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)}
                                      for sg in segs for w in sg.words]), encoding="utf-8")
        clips.append(json.loads(cj.read_text(encoding="utf-8")))
    ov_p = job.p("cuts.overrides.json")
    ok_twice = {" ".join(norm(t) for t in ph.split()) for ph in
                (json.loads(ov_p.read_text(encoding="utf-8")).get("said_twice_ok", []) if ov_p.exists() else [])}
    N = [[norm(w["w"]) for w in c if norm(w["w"])] for c in clips]
    offs, t = [], 0.0
    for k in cuts["keep"]:
        offs.append(t)
        t += k["out"] - k["in"] + k.get("hold", 0.0)

    def flag(where, words, kind):
        if " ".join(words) not in ok_twice:
            doubles.append(f"said twice @ {where:.2f}s (timeline) — {kind}: '{' '.join(words)}'")

    for i in range(len(N) - 1):
        A, B = N[i], N[i + 1]
        # the join repeats itself: "... this video | this video is"
        k = next((k for k in range(min(5, len(A), len(B)), 0, -1) if A[-k:] == B[:k]), 0)
        if k:
            flag(offs[i + 1], B[:k], "both sides of a join")
            continue
        # a retake left in: the next clip starts with words the tail of this one already began ("like start scro- | like start scrolling")
        for k in range(min(4, len(B)), 1, -1):
            tail = A[-(k + 4):]
            # two words only count right at the cut ("…like start scro- | like start scrolling"); further back they are
            # parallel phrasing is common.
            lo = 0 if k >= 3 else max(0, len(tail) - 3)
            if any(tail[j:j + k] == B[:k] for j in range(lo, len(tail) - k + 1)):
                flag(offs[i + 1], B[:k], "the clip before already starts this line")
                break
    for i, A in enumerate(N):   # a restart inside one clip: "if you feel if you feel like"
        for k in (4, 3, 2):
            hit = next((j for j in range(len(A) - 2 * k + 1) if A[j:j + k] == A[j + k:j + 2 * k]), None)
            if hit is not None:
                flag(offs[i] + clips[i][min(hit + k, len(clips[i]) - 1)]["s"], A[hit:hit + k], "restarted inside a clip")
                break
    rows = [f"# The cut as heard, clip by clip ({args.model}, each clip on its own)", "",
            "Read it start to finish: every sentence complete, nothing said twice, no aside to the editor left in.", ""]
    for i, c in enumerate(clips):
        rows.append(f"- `{offs[i]:6.2f}s` c{i:02d} (source {cuts['keep'][i]['in']:.2f}–{cuts['keep'][i]['out']:.2f}) — {' '.join(w['w'] for w in c)}")
    # ASR sometimes erases a false start even on an isolated take. Don't auto-delete
    # a genuine interjection or rhythmic repetition. Give the editor a short listen list.
    speech = job.p("preview", "spine.mp4")
    if speech.exists():
        suspects = retake_candidates(speech, cuts["keep"], N)
        if suspects:
            rows.extend(["", "## Replay these joins before export", ""])
            for at, reason in suspects:
                rows.append(f"- {at:.2f}s — {reason}")
                print(f"  review {at:.2f}s — {reason}")
    job.p("review").mkdir(exist_ok=True)
    job.p("review", "cut-script.md").write_text(chr(10).join(rows) + chr(10), encoding="utf-8")

for d in doubles:
    print(" ", d)
if problems:
    print(f"  raw transcript vs spine — {len(problems)} differences (advisory: the raw mis-times retakes; read review/cut-script.md):")
for p in problems:
    print("   ", p)
ok = not doubles
job.gate("cut_coverage", "pass" if ok else "fail")
job.note("rough_cut", f"verify-cut: {len(doubles)} said twice · raw vs spine {len(a)} meant, {len(b)} heard, match {ratio:.0%}, {len(problems)} advisory")
print(f"verify-cut: {'pass' if ok else 'FAIL'} · {len(clips)} clips heard alone · {len(doubles)} said twice · "
      f"raw vs spine match {ratio:.0%} ({len(problems)} advisory) → review/cut-script.md")
sys.exit(0 if ok else 1)
