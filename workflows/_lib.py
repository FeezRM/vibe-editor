"""Shared helpers for every workflow node: job folder, RUN.md state, preset numbers, ffprobe.

Nodes exchange files, not chat. This module is the only place that knows the job layout.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def configure_media_tools():
    """Use the pinned executables in uv installs, or the system pair in manual installs."""
    try:
        import ffmpeg_binaries as tools
    except ModuleNotFoundError as exc:
        if exc.name != "ffmpeg_binaries":
            raise
        return
    # Avoid the package's on-demand downloader on platforms without a binary wheel.
    if tools.FFMPEG_FOLDER and tools.FFPROBE_PATH:
        folder = str(tools.FFMPEG_FOLDER)
        path = os.environ.get("PATH", "")
        if path.split(os.pathsep)[0] != folder:
            os.environ["PATH"] = folder + os.pathsep + path


configure_media_tools()

NODE_ORDER = ["intake", "transcript", "rough_cut", "captions", "graphics", "audio", "pacing", "export"]


def die(msg: str, code: int = 1):
    print(f"FAIL: {msg}", file=sys.stderr)
    sys.exit(code)


def now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sh(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def ffprobe(path: Path) -> dict:
    r = sh(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    if r.returncode != 0:
        die(f"ffprobe failed on {path}: {r.stderr.strip()}")
    info = json.loads(r.stdout)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    fps = 30.0
    if v and v.get("r_frame_rate"):
        n, d = v["r_frame_rate"].split("/")
        fps = float(n) / float(d) if float(d) else 30.0
    w, h = (int(v["width"]), int(v["height"])) if v else (0, 0)
    # iPhone .MOV stores 3840x2160 with a ±90° display matrix; ffmpeg autorotates on decode, so report
    # the displayed size or a vertical raw is filed as horizontal.
    rot = next((sd.get("rotation") for sd in (v or {}).get("side_data_list", []) if "rotation" in sd), None)
    if rot is None:
        rot = (v or {}).get("tags", {}).get("rotate")
    if rot is not None and abs(int(float(rot))) % 180 == 90:
        w, h = h, w
    return {
        "duration": float(info["format"].get("duration", 0)),
        "width": w,
        "height": h,
        "fps": fps,
        "has_audio": a is not None,
    }


def sha256(path: Path, limit_mb: int = 64) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read(limit_mb * 1024 * 1024))
    return h.hexdigest()[:16]


# ---------------------------------------------------------------------------
# preset numbers
# ---------------------------------------------------------------------------

def _deep_merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        out[k] = _deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_numbers(preset: str = "vertical/default") -> dict:
    """numbers.json of a preset. A preset may carry `"extends": "vertical/default"` and only the keys it changes."""
    p = REPO / "presets" / preset / "numbers.json"
    if not p.exists():
        die(f"preset numbers not found: {p}")
    d = json.loads(p.read_text(encoding="utf-8"))
    parent = d.pop("extends", None)
    if parent:
        if parent == preset:
            die(f"preset {preset} extends itself")
        d = _deep_merge(load_numbers(parent), d)
    return d


def preset_file(preset: str, rel: str) -> Path:
    """A file (or folder) of a preset — fonts/, sfx.json, transcript-corrections.json… — falling back to the parent
    the preset extends. Returns the first path that exists, or the preset's own path when nothing does."""
    own = REPO / "presets" / preset / rel
    if own.exists():
        return own
    np_ = REPO / "presets" / preset / "numbers.json"
    parent = json.loads(np_.read_text(encoding="utf-8")).get("extends") if np_.exists() else None
    return preset_file(parent, rel) if parent and parent != preset else own


def load_brand() -> dict:
    p = REPO / "brand" / "brand.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


# ---------------------------------------------------------------------------
# RUN.md — YAML-ish front matter we read and write ourselves (no PyYAML dependency)
# ---------------------------------------------------------------------------

class Job:
    def __init__(self, job_dir: str | Path):
        self.dir = Path(job_dir).resolve()
        self.run_md = self.dir / "RUN.md"
        if not self.run_md.exists():
            die(f"no RUN.md in {self.dir} — create the job with workflows/new-job.py")
        self.state = self._read()
        self.numbers = load_numbers(self.state.get("preset", "vertical/default"))
        # a job may override the look for its own footage (projects/<job>/numbers.json, same shape): a standing, roaming
        # shot needs a wider camera than the look's seated framing (9287-v2)
        if (self.dir / "numbers.json").exists():
            self.numbers = _deep_merge(self.numbers, json.loads((self.dir / "numbers.json").read_text(encoding="utf-8")))
        self.brand = load_brand()

    # paths ---------------------------------------------------------------
    def p(self, *parts) -> Path:
        return self.dir.joinpath(*parts)

    def read_json(self, *parts):
        return json.loads(self.p(*parts).read_text(encoding="utf-8"))

    def write_json(self, obj, *parts):
        path = self.p(*parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    @property
    def source(self) -> Path:
        return self.p(self.state["source"])

    @property
    def fps(self) -> float:
        return float(self.state.get("fps", 30))

    # state ---------------------------------------------------------------
    def _read(self) -> dict:
        text = self.run_md.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
        if not m:
            die("RUN.md has no front matter")
        self._body = m.group(2)
        return _parse_front(m.group(1))

    def save(self):
        self.run_md.write_text("---\n" + _dump_front(self.state) + "\n---\n" + self._body, encoding="utf-8")

    def node_status(self, node: str) -> str:
        return self.state.get("nodes", {}).get(node, {}).get("status", "pending")

    def require(self, node: str):
        """Refuse to run when a predecessor is not done."""
        idx = NODE_ORDER.index(node)
        for prev in NODE_ORDER[:idx]:
            if self.node_status(prev) != "done":
                die(f"node '{node}' needs '{prev}' done first (status: {self.node_status(prev)})", 3)

    def mark(self, node: str, status: str, invalidate: bool = True, **fields):
        nodes = self.state.setdefault("nodes", {})
        entry = {"status": status, "at": now()}
        entry.update(fields)
        nodes[node] = entry
        if status == "done" and invalidate:
            for later in NODE_ORDER[NODE_ORDER.index(node) + 1:]:
                if nodes.get(later, {}).get("status") == "done":
                    nodes[later]["status"] = "stale"
        self.save()

    def gate(self, name: str, result: str):
        self.state.setdefault("gates", {})[name] = result
        self.save()

    def note(self, node: str, text: str):
        self._body = self._body.rstrip("\n") + f"\n- {node}: {text}\n"
        self.save()

    @property
    def brief(self) -> str:
        m = re.search(r"## Brief\n(.*?)(?:\n## |\Z)", self._body, re.S)
        return m.group(1).strip() if m else ""


def _parse_scalar(v: str):
    v = v.strip()
    if v in ("true", "false"):
        return v == "true"
    if v == "null" or v == "":
        return None
    try:
        return int(v)
    except ValueError:
        pass
    try:
        return float(v)
    except ValueError:
        pass
    if v.startswith("{") and v.endswith("}"):
        out = {}
        for part in _split_top(v[1:-1]):
            if ":" in part:
                k, val = part.split(":", 1)
                out[k.strip()] = _parse_scalar(val)
        return out
    if v.startswith("[") and v.endswith("]"):
        return [_parse_scalar(x) for x in _split_top(v[1:-1]) if x.strip()]
    return v.strip("'\"")


def _split_top(s: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "{[":
            depth += 1
        elif ch in "}]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur)
    return out


def _parse_front(text: str) -> dict:
    root: dict = {}
    stack = [(-1, root)]
    for line in text.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        key, _, val = line.strip().partition(":")
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if val.strip() == "":
            child: dict = {}
            parent[key] = child
            stack.append((indent, child))
        else:
            parent[key] = _parse_scalar(val)
    return root


def _dump_scalar(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "null"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}: {_dump_scalar(x)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_dump_scalar(x) for x in v) + "]"
    if isinstance(v, float):
        return f"{v:.3f}".rstrip("0").rstrip(".")
    s = str(v).replace("\\", "/")   # paths are the only backslash source; a Windows path must not be re-escaped on every rewrite
    return s if re.match(r"^[A-Za-z0-9_./:@+-]+$", s) else json.dumps(s)


def _dump_front(d: dict, indent: int = 0) -> str:
    lines = []
    for k, v in d.items():
        pad = "  " * indent
        if isinstance(v, dict) and v and all(isinstance(x, dict) for x in v.values()):
            lines.append(f"{pad}{k}:")
            lines.append(_dump_front(v, indent + 1))
        elif isinstance(v, dict) and v and k in ("nodes", "gates"):
            lines.append(f"{pad}{k}:")
            for kk, vv in v.items():
                lines.append(f"{pad}  {kk}: {_dump_scalar(vv)}")
        else:
            lines.append(f"{pad}{k}: {_dump_scalar(v)}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# time mapping between source and timeline through cuts.json
# ---------------------------------------------------------------------------

class Timeline:
    """Map source seconds -> timeline seconds using the EDL's keep ranges.

    A keep may carry `hold` seconds: its last frame is frozen that long after `out` (a silent beat that
    b-roll with its own audio fills — cuts.overrides.json "holds"). Hold time maps back to the frozen `out`."""

    def __init__(self, cuts: dict):
        self.keep = cuts["keep"]
        self.offsets = []
        t = 0.0
        for k in self.keep:
            self.offsets.append(t)
            t += k["out"] - k["in"] + k.get("hold", 0.0)
        self.duration = t

    def holds(self) -> list[tuple[float, float]]:
        """Timeline windows [start, end) that are frozen frames."""
        return [(off + k["out"] - k["in"], off + k["out"] - k["in"] + k["hold"])
                for k, off in zip(self.keep, self.offsets) if k.get("hold")]

    def to_timeline(self, src_t: float) -> float | None:
        for k, off in zip(self.keep, self.offsets):
            if k["in"] - 1e-6 <= src_t <= k["out"] + 1e-6:
                return off + (src_t - k["in"])
        return None

    def to_source(self, tl_t: float) -> float | None:
        for k, off in zip(self.keep, self.offsets):
            d = k["out"] - k["in"]
            if off - 1e-6 <= tl_t <= off + d + 1e-6:
                return k["in"] + (tl_t - off)
            if k.get("hold") and off + d < tl_t <= off + d + k["hold"] + 1e-6:
                return k["out"]
        return None
