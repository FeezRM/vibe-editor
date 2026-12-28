from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"workflows"))
from _layout import caption, DEFAULT_FONT, face, local, wrap
from _motion import follow, lens
from _mix import mix, samples
from _render_check import check_render
from _polish import from_cut, read, render, validate, write
from _retakes import head_echo


class Motion(unittest.TestCase):
    def test_slow_push_across_cuts(self):
        for fps in (24, 25, 30, 60):
            z = lens(fps*9, fps, 1.25, [fps*4])
            self.assertAlmostEqual(z[fps*4], 1.315)
            self.assertAlmostEqual(z[-1], 1.25)
            self.assertLess(abs(np.diff(z)).max()*fps, .053)
            self.assertLess(abs(np.diff(z, 2)).max()*fps**2, .08)

    def test_tiny_takes_and_tracking_loss(self):
        for length in (1, 3, 125):
            pts = np.tile([200., 202., 45.], (length, 1))
            self.assertTrue(np.allclose(follow(pts, 24), pts[:, :2]))
        pts[5:9] = np.nan
        self.assertTrue(np.isfinite(follow(pts, 24)).all())
        with self.assertRaises(ValueError):
            follow(pts*np.nan, 24)

    def test_silence_does_not_flag_a_retake(self):
        self.assertEqual(head_echo(np.zeros(16000)), (0, 0))

    def test_repeated_onset_inside_a_take(self):
        data = np.zeros(16000)
        burst = np.random.default_rng(0).normal(size=4000)*np.hanning(4000)
        data[:4000] = data[6400:10400] = burst
        score, delay = head_echo(data)
        self.assertGreater(score, .85)
        self.assertAlmostEqual(delay, .4, places=2)


class Plan(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.job = Path(temp.name)
        (self.job/"source.mp4").touch()
        self.base = dict(version=1, source="source.mp4", fps=24, camera="locked", shots=[[0, 48]],
                         captions=[[0, "Hi", False]], panels=[])
        probe = patch("_polish.ffprobe", return_value=dict(width=1080, has_audio=True, duration=2))
        probe.start()
        self.addCleanup(probe.stop)

    def test_no_escape(self):
        for path in ("../source.mp4", "/raw.mp4", "Z:/video", "a\\b", "https://example.org/v"):
            with self.assertRaises(ValueError):
                local(self.job, path)

    def test_same_face_and_center(self):
        for s in ("I", "Title", "the answer", "$20", "jump"):
            ink, _, mask = caption(DEFAULT_FONT, 88, s, False)
            _, _, accent = caption(DEFAULT_FONT, 88, s, True)
            self.assertTrue(np.array_equal(mask, accent))
            x = np.where(mask)[1]
            self.assertLessEqual(abs((x.min()+x.max()+1)/2-540), 2)

    def test_wrap_at_word(self):
        words = [{"s": i, "w": "something"} for i in range(2)]
        cues = wrap([dict(s=0, words=words)], face(DEFAULT_FONT, 88), 24)
        self.assertEqual(cues, [[0, "something", False], [24, "something", False]])

    def test_wrap_avoids_a_four_frame_orphan(self):
        words = [{"s": s, "w": w} for s, w in zip([0, .6, .94, 1.06], "1000 dollars is how".split())]
        cues = wrap([dict(s=0, e=1.2, words=words)], face(DEFAULT_FONT, 88), 24)
        self.assertEqual([cue[1] for cue in cues], ["1000 dollars", "is how"])

    def test_bad_plans_fail(self):
        card = dict(kind="card", title="Proof", focus="Detail", start=0, end=24)
        validate(self.job, dict(self.base, panels=[card]))
        for change in [dict(font_size=48), dict(fps=29.97), dict(emphasis=[20]), dict(shots=[[1, 48]]),
                       dict(captions=[[0, "Long "*15+"line", True]]), dict(captions=[[48, "Late", False]]),
                       dict(captions=[[0, "A", True], [0, "B", False]]), dict(captions=[[0, "A", 1]]),
                       dict(panels=[card, card]), dict(panels=[dict(card, y=1000)]),
                       dict(panels=[dict(card, lines=["a", "b", "c"])]), dict(audio=dict(mix="a", music="b")),
                       dict(audio=dict(effects=[dict(frame=-1, file="source.mp4")]))]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(self.job, dict(self.base, **change))

    def test_replanning_preserves_edit(self):
        write(self.job/"vibe.json", self.base)
        write(self.job/"cuts.json", dict(source="source.mp4", fps=24, keep=[{"in": .125, "out": 1.125}]))
        write(self.job/"captions.json", dict(duration=1, groups=[dict(s=0, words=[dict(w="Start", s=.1)])]))
        path = from_cut(self.job)
        self.assertEqual(path.name, "vibe.next.json")
        self.assertEqual(read(path)["shots"], [[.125, 24]])
        self.assertEqual(read(self.job/"vibe.json"), self.base)
        write(self.job/"captions.json", dict(duration=2, groups=[]))
        with self.assertRaises(ValueError):
            from_cut(self.job)

    def test_variant_protection(self):
        (self.job/"variants/v1").mkdir(parents=True)
        for name in ("v1", "../old", "a/b"):
            with self.assertRaises(ValueError):
                render(self.job, self.base, name)

    def test_skill_parity(self):
        subprocess.run([sys.executable, str(ROOT/"scripts/sync-skills.py"), "--check"], check=True)


class Export(unittest.TestCase):
    def test_repeat_demo_uses_a_new_folder(self):
        sys.path.insert(0, str(ROOT))
        from vibe import next_demo
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertEqual(next_demo(root).name, "vibe-demo")
            (root/"vibe-demo").mkdir()
            (root/"vibe-demo-2").mkdir()
            self.assertEqual(next_demo(root).name, "vibe-demo-3")

    def test_missing_ffmpeg_names_the_fix(self):
        sys.path.insert(0, str(ROOT))
        from vibe import require_media_tools
        for platform, fix in (("darwin", "brew install ffmpeg"), ("linux", "add it to PATH")):
            with patch("vibe.shutil.which", return_value=None), patch("vibe.sys.platform", platform):
                with self.assertRaisesRegex(ValueError, fix):
                    require_media_tools()

    def test_real_export_and_audio_mismatch(self):
        with tempfile.TemporaryDirectory() as folder:
            job = Path(folder)/"demo"
            subprocess.run([sys.executable, str(ROOT/"vibe.py"), "demo", str(job)], check=True)
            dest = job/"variants/demo"
            plan = read(job/"vibe.json")
            self.assertEqual(plan, read(dest/"vibe.json"))
            report = read(dest/"review.json")
            self.assertFalse(report["errors"])
            self.assertEqual(int(report["video"]["nb_frames"]), 96)
            self.assertGreater(report["minimum_caption_coverage"], .95)
            self.assertLess(max(map(abs, report["audio_offsets_ms"])), 10)
            spec = dict(music="demo.mp4", effects=[dict(frame=32, file="demo.mp4")])
            voice, track = mix(job, dict(plan, audio=spec), job)
            self.assertEqual(len(voice), 4*48000)
            self.assertEqual(len(samples(track, 0, len(voice))), len(voice))
            wrong = check_render(dest/"demo.demo.mp4", 96, 24, voice[::-1])
            self.assertTrue(any("Voice mismatch" in msg for msg in wrong["errors"]))


if __name__ == "__main__":
    unittest.main()
