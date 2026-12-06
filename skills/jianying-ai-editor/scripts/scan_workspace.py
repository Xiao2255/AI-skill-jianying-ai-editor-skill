import argparse
import json
import re
import subprocess
from pathlib import Path

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".flv", ".m4v"}
AUDIO_EXTS = {".mp3", ".wav", ".flac", ".aac", ".m4a", ".ogg"}


def run_cmd(cmd: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.returncode, proc.stdout, proc.stderr


def probe_media(path: Path) -> dict:
    code, out, err = run_cmd([
        "ffprobe", "-v", "quiet", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ])
    if code != 0 or not out.strip():
        return {"path": str(path), "name": path.name, "error": err.strip() or "ffprobe failed"}

    data = json.loads(out)
    fmt = data.get("format", {})
    streams = data.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    fps = None
    if v_stream and v_stream.get("avg_frame_rate") and v_stream["avg_frame_rate"] != "0/0":
        num, den = v_stream["avg_frame_rate"].split("/")
        fps = round(float(num) / float(den), 2) if float(den) != 0 else None

    return {
        "path": str(path),
        "name": path.name,
        "duration_sec": round(float(fmt.get("duration", 0.0)), 3),
        "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
        "width": int(v_stream["width"]) if v_stream and "width" in v_stream else None,
        "height": int(v_stream["height"]) if v_stream and "height" in v_stream else None,
        "fps": fps,
        "has_audio": a_stream is not None,
    }


def detect_scene_cuts(path: Path, threshold: float = 0.35) -> list[float]:
    code, _, err = run_cmd([
        "ffmpeg", "-i", str(path),
        "-filter:v", f"select='gt(scene,{threshold})',showinfo",
        "-f", "null", "-",
    ])
    if code != 0:
        return []
    cuts = []
    for m in re.finditer(r"pts_time:(\d+(?:\.\d+)?)", err):
        cuts.append(round(float(m.group(1)), 3))
    return cuts


def extract_contact_sheet(path: Path, out_img: Path, duration: float, cols: int = 4, rows: int = 3) -> str | None:
    if duration <= 0:
        return None
    total_frames = cols * rows
    fps = max(total_frames / max(duration, 0.5), 0.05)
    out_img.parent.mkdir(parents=True, exist_ok=True)
    code, _, _ = run_cmd([
        "ffmpeg", "-y", "-i", str(path),
        "-vf", f"fps={fps:.4f},scale=320:-1,tile={cols}x{rows}",
        "-frames:v", "1", "-q:v", "4", str(out_img),
    ])
    return str(out_img) if code == 0 and out_img.exists() else None


def scan_dir(
    folder: Path,
    exts: set[str],
    frames_dir: Path | None = None,
    analyze_scenes: bool = False,
    recursive: bool = False,
) -> list[dict]:
    if not folder.exists():
        return []
    results = []
    iterator = sorted(folder.rglob("*")) if recursive else sorted(folder.iterdir())
    for p in iterator:
        if p.is_file() and p.suffix.lower() in exts:
            info = probe_media(p)
            if analyze_scenes and p.suffix.lower() in VIDEO_EXTS and info.get("duration_sec", 0) > 0:
                cuts = detect_scene_cuts(p)
                info["scene_cuts_sec"] = cuts
                if cuts:
                    boundaries = [0.0] + cuts + [info["duration_sec"]]
                    shot_lens = [round(boundaries[i + 1] - boundaries[i], 2) for i in range(len(boundaries) - 1)]
                    info["avg_shot_len_sec"] = round(sum(shot_lens) / len(shot_lens), 2)
                    info["shot_count"] = len(shot_lens)
            if frames_dir is not None and p.suffix.lower() in VIDEO_EXTS and info.get("duration_sec", 0) > 0:
                sheet = extract_contact_sheet(p, frames_dir / f"{p.stem}_sheet.jpg", info["duration_sec"])
                if sheet:
                    info["contact_sheet"] = sheet
            results.append(info)
    return results


def read_links_file(links_path: Path) -> list[str]:
    if not links_path.exists():
        return []
    urls = []
    for line in links_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.search(r"https?://\S+", line)
        if m:
            urls.append(m.group(0))
    return urls


def main():
    parser = argparse.ArgumentParser(description="Scan video editing workspace and extract metadata.")
    parser.add_argument("--workspace", default=".", help="Workspace root directory (default: current directory)")
    parser.add_argument("--no-frames", action="store_true", help="Skip contact sheet generation")
    args = parser.parse_args()

    ws = Path(args.workspace).resolve()
    work_dir = ws / "work"
    work_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = None if args.no_frames else (work_dir / "frames")

    manifest = {
        "workspace": str(ws),
        "reference": scan_dir(ws / "reference", VIDEO_EXTS, frames_dir=frames_dir, analyze_scenes=True),
        "reference_links": read_links_file(ws / "reference" / "links.txt"),
        "footage": scan_dir(ws / "footage", VIDEO_EXTS, frames_dir=frames_dir, analyze_scenes=False, recursive=True),
        "audio": scan_dir(ws / "audio", AUDIO_EXTS | VIDEO_EXTS, frames_dir=None, analyze_scenes=False, recursive=True),
    }

    out_path = work_dir / "workspace_manifest.json"
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Manifest written to: {out_path}")
    print(f"  Reference videos : {len(manifest['reference'])}")
    print(f"  Reference links  : {len(manifest['reference_links'])}")
    print(f"  Footage clips    : {len(manifest['footage'])}")
    print(f"  Audio files      : {len(manifest['audio'])}")


if __name__ == "__main__":
    main()
