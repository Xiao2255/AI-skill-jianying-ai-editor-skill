import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import pyJianYingDraft as draft
from pyJianYingDraft import Timerange, ClipSettings


def detect_default_draft_root() -> str:
    env_override = os.environ.get("JIANYING_DRAFT_ROOT")
    if env_override:
        return env_override
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return str(Path(local_app_data) / "JianyingPro" / "User Data" / "Projects" / "com.lveditor.draft")
    return str(Path.home() / "AppData" / "Local" / "JianyingPro" / "User Data" / "Projects" / "com.lveditor.draft")


def sec_to_us(sec: float) -> int:
    return int(round(float(sec) * 1_000_000))


def resolve_path(path_str: str, base_dir: Path | None) -> str:
    p = Path(path_str)
    if p.is_absolute():
        return str(p)
    if base_dir is not None:
        return str((base_dir / p).resolve())
    return str(p.resolve())


def build_from_plan(plan_path: Path, draft_root: str) -> str:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    base_dir = Path(plan["workspace"]) if plan.get("workspace") else plan_path.parent.parent

    draft_name = plan.get("draft_name", "AI_Edited_Video")
    width = int(plan.get("width", 1920))
    height = int(plan.get("height", 1080))
    fps = int(plan.get("fps", 30))

    draft_folder = draft.DraftFolder(draft_root)
    try:
        script = draft_folder.create_draft(draft_name, width, height, fps=fps, allow_replace=True)
    except PermissionError:
        draft_name = f"{draft_name}_{datetime.now().strftime('%H%M%S')}"
        script = draft_folder.create_draft(draft_name, width, height, fps=fps, allow_replace=True)

    video_clips = plan.get("clips", [])
    audio_clips = plan.get("audio", [])
    subtitles = plan.get("subtitles", [])

    if video_clips:
        video_track = script.append_track(draft.TrackSpec(draft.TrackType.video))
        cursor_us = 0
        for clip in video_clips:
            src_path = resolve_path(clip["source"], base_dir)
            if not os.path.exists(src_path):
                raise FileNotFoundError(f"Video clip not found: {src_path}")

            src_start = float(clip.get("src_start", 0.0))
            src_end = float(clip["src_end"])
            src_dur = src_end - src_start
            if src_dur <= 0:
                raise ValueError(f"Invalid source range for {src_path}: {src_start}..{src_end}")

            speed = float(clip.get("speed", 1.0))
            dst_start_us = sec_to_us(clip["dst_start"]) if "dst_start" in clip else cursor_us
            dst_dur_us = sec_to_us(clip["dst_duration"]) if "dst_duration" in clip else int(round(sec_to_us(src_dur) / speed))

            seg = draft.VideoSegment(
                src_path,
                Timerange(dst_start_us, dst_dur_us),
                source_timerange=Timerange(sec_to_us(src_start), sec_to_us(src_dur)),
                speed=speed,
                volume=float(clip.get("volume", 1.0)),
            )

            trans_name = clip.get("transition")
            if trans_name and hasattr(draft.TransitionType, trans_name):
                trans_dur = sec_to_us(clip["transition_duration"]) if "transition_duration" in clip else None
                seg.add_transition(getattr(draft.TransitionType, trans_name), duration=trans_dur)

            script.add_segment(seg, video_track)
            cursor_us = max(cursor_us, dst_start_us + dst_dur_us)

    if audio_clips:
        audio_track = script.append_track(draft.TrackSpec(draft.TrackType.audio))
        for item in audio_clips:
            src_path = resolve_path(item["source"], base_dir)
            if not os.path.exists(src_path):
                raise FileNotFoundError(f"Audio file not found: {src_path}")

            src_start = float(item.get("src_start", 0.0))
            dst_start = float(item.get("dst_start", 0.0))
            dst_dur = float(item["dst_duration"])
            speed = float(item.get("speed", 1.0))

            seg = draft.AudioSegment(
                src_path,
                Timerange(sec_to_us(dst_start), sec_to_us(dst_dur)),
                source_timerange=Timerange(sec_to_us(src_start), int(round(sec_to_us(dst_dur) * speed))),
                speed=speed,
                volume=float(item.get("volume", 0.6)),
            )
            fade_in = item.get("fade_in")
            fade_out = item.get("fade_out")
            if fade_in or fade_out:
                seg.add_fade(sec_to_us(fade_in or 0.0), sec_to_us(fade_out or 0.0))

            script.add_segment(seg, audio_track)

    if subtitles:
        text_track = script.append_track(draft.TrackSpec(draft.TrackType.text))
        for sub in subtitles:
            start = float(sub["start"])
            end = float(sub["end"])
            if end <= start:
                continue
            color = tuple(sub.get("color", [1.0, 1.0, 1.0]))
            size = float(sub.get("size", 8.0))
            transform_y = float(sub.get("y", -0.75))

            seg = draft.TextSegment(
                sub["text"],
                Timerange(sec_to_us(start), sec_to_us(end - start)),
                style=draft.TextStyle(size=size, color=color),
                clip_settings=ClipSettings(transform_y=transform_y),
            )
            script.add_segment(seg, text_track)

    script.save()
    return draft_name


def main():
    parser = argparse.ArgumentParser(description="Build a JianyingPro draft from edit_plan.json.")
    parser.add_argument("--plan", default="work/edit_plan.json", help="Path to edit_plan.json")
    parser.add_argument(
        "--draft-root",
        default=detect_default_draft_root(),
        help="JianyingPro draft root directory (defaults to %%LOCALAPPDATA%%\\JianyingPro\\... or JIANYING_DRAFT_ROOT env var)",
    )
    args = parser.parse_args()

    draft_name = build_from_plan(Path(args.plan).resolve(), args.draft_root)
    print(f"SUCCESS: Built JianyingPro draft '{draft_name}' in {args.draft_root}")


if __name__ == "__main__":
    main()
