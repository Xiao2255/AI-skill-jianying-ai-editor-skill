---
name: jianying-ai-editor
description: >-
  AI-driven video editing workflow for JianyingPro (剪映专业版) on Windows.
  Use this skill whenever the user asks to edit a video, assemble gaming/vlog/commentary
  footage into a Jianying draft, imitate a reference video's editing style, fetch public
  reference/footage clips online, or generate a ready-to-edit JianyingPro timeline.
---

# Jianying AI Video Editor

This skill enables an AI agent to analyze a reference video and raw footage (or source public footage online), author a structured edit plan, and generate a ready-to-edit **JianyingPro (剪映专业版)** draft on Windows.

## Environment & Prerequisites

* **Workspace Layout** (use the user's active workspace directory `<WORKSPACE>`):
  * `reference/` — Reference video(s) defining pacing, shot length, transitions, and subtitle style. May also contain `links.txt` with one public URL per line.
  * `footage/` — Raw video clips. Subfolder `footage/downloaded/` stores online supplemental clips fetched by the agent.
  * `audio/` — Optional BGM or voiceover audio files.
  * `work/` — Auto-generated manifests (`workspace_manifest.json`), contact sheets (`work/frames/`), and `edit_plan.json`.
* **Required Tools**:
  * Python 3.10+ with `pyJianYingDraft>=0.3.1` and `yt-dlp` installed (prefer the workspace's `.venv\Scripts\python.exe` if present, otherwise `python`).
  * `ffmpeg` and `ffprobe` available in `PATH`.
* **JianyingPro Draft Directory**:
  * Auto-detected from `%LOCALAPPDATA%\JianyingPro\User Data\Projects\com.lveditor.draft`, or overridden via `JIANYING_DRAFT_ROOT` env var or `--draft-root`.
* **JianyingPro 6.0+ / 8.x Compatibility Rule**:
  * Existing drafts saved by JianyingPro 6.0+ are encrypted — **never attempt to read or modify an existing encrypted draft**.
  * **Always create a fresh draft** using `pyJianYingDraft >= 0.3.1` (`DraftFolder.create_draft(..., allow_replace=True)` with `append_track(TrackSpec(...))`), which JianyingPro 8.x opens cleanly.
  * If a draft is currently open/locked in JianyingPro, `build_draft.py` automatically falls back to a timestamped draft name.

---

## Editing Workflow

### Step 0 (Optional): Fetch Reference Links or Online Footage
Use [fetch_media.py](./scripts/fetch_media.py) whenever:
* The user provides only a **reference video URL** (in chat or inside `reference/links.txt`):
  ```powershell
  python "<SKILL_DIR>\scripts\fetch_media.py" "<URL>" --target reference --workspace "<WORKSPACE>"
  # Or batch download from reference/links.txt:
  python "<SKILL_DIR>\scripts\fetch_media.py" --from-links "<WORKSPACE>\reference\links.txt" --target reference --workspace "<WORKSPACE>"
  ```
* Specific **supplemental footage** is missing or the user wants AI to source clips online: use web search to find legitimate public video URLs (official game trailers, gameplay showcases, CC/royalty-free clips), then download only the needed clip into `footage/downloaded/`:
  ```powershell
  python "<SKILL_DIR>\scripts\fetch_media.py" "<URL>" --target footage --workspace "<WORKSPACE>" --start 00:00:10 --end 00:00:25 --name trailer_clip
  ```
* You need to **extract BGM/audio** from a public video URL into `audio/`:
  ```powershell
  python "<SKILL_DIR>\scripts\fetch_media.py" "<URL>" --target audio --workspace "<WORKSPACE>"
  ```
* **Policy & Fallback**: Never attempt to bypass logins, paywalls, or CAPTCHA/anti-bot gates. If `yt-dlp` fails due to platform restrictions, report the blocked URL to the user and ask them to save or screen-record the clip into `reference/` or `footage/`.

### Step 1: Scan the Workspace
Run [scan_workspace.py](./scripts/scan_workspace.py) to probe all media files, detect scene cuts in `reference/`, and generate lightweight contact sheets in `work/frames/`:

```powershell
python "<SKILL_DIR>\scripts\scan_workspace.py" --workspace "<WORKSPACE>"
```

Read `work/workspace_manifest.json` to inspect discovered files, durations, resolutions, FPS, and reference scene cut timestamps.
If `footage/` is empty:
* If the user provided a video topic/prompt and wants AI to source clips online, break the topic into a shot list, search for legitimate public sources, download needed clips into `footage/downloaded/` via `fetch_media.py`, and re-run `scan_workspace.py`.
* Otherwise, ask the user to drop footage into `footage/` or specify a topic to search online.

### Step 2: Analyze the Reference Style
* Review `reference` entries in `work/workspace_manifest.json` (`avg_shot_len_sec`, `scene_cuts_sec`, resolution/aspect ratio).
* Inspect the generated `contact_sheet` image (or the reference video directly if short) to understand visual pacing, color mood, subtitle placement, and transitions.
* Summarize a concise style brief (aspect ratio, average shot duration, pacing curve, transition style, subtitle style).

### Step 3: Analyze Footage & Select Highlights
* Inspect each footage clip's `contact_sheet` (and extract finer per-second frames via `ffmpeg` if needed for precise highlight timing).
* For gaming/montage videos: prioritize high-action moments (kills, ultimates, boss reveals, clean transitions) and match cuts to BGM beats or reference shot lengths.
* For commentary/vlog videos: trim dead air and highlight key moments with clean subtitles and subtle pacing shifts.

### Step 4: Write `work/edit_plan.json`
Create `<WORKSPACE>/work/edit_plan.json` following the schema in [edit_plan_schema.md](./references/edit_plan_schema.md).

Verify that:
* Every `src_start` / `src_end` is strictly within the source file's `duration_sec`.
* Total timeline duration matches the user's goal (and BGM length if provided).
* `draft_name` is descriptive and unique.

### Step 5: Generate the JianyingPro Draft
Run [build_draft.py](./scripts/build_draft.py):

```powershell
python "<SKILL_DIR>\scripts\build_draft.py" --plan "<WORKSPACE>\work\edit_plan.json"
```

Confirm the command prints `SUCCESS: Built JianyingPro draft '<draft_name>'`, then tell the user:
1. The exact draft name to open in **剪映专业版** (remind them to reopen/refresh Jianying if it was already open).
2. A brief summary of the clips selected, total duration, pacing, and any suggested manual polish in Jianying.
3. Remind them that once they finish exporting in JianyingPro, they can tell you to clean up the workspace so old references/footage never pollute the next video.

### Step 6: Clean Up Workspace After Editing (Prevent Cross-Project Pollution)
**CRITICAL RULE**: JianyingPro drafts reference `footage/` and `audio/` by absolute file path. Deleting referenced media *before* the user exports in JianyingPro will cause **"Media Offline / 素材丢失"**.

Use [cleanup_workspace.py](./scripts/cleanup_workspace.py) in the right mode:
* **Before export (safe cleanup — removes `reference/`, `work/`, resets `links.txt`, and deletes unused clips while keeping files referenced by the current draft)**:
  ```powershell
  python "<SKILL_DIR>\scripts\cleanup_workspace.py" --workspace "<WORKSPACE>" --mode safe
  ```
* **After the user confirms the video is exported in JianyingPro (full cleanup — empties `reference/`, `footage/`, `audio/`, `work/` for a clean slate)**:
  ```powershell
  python "<SKILL_DIR>\scripts\cleanup_workspace.py" --workspace "<WORKSPACE>" --mode all --confirm-exported
  ```
