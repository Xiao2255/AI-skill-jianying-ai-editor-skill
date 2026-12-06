# `edit_plan.json` Schema Reference

`scripts/build_draft.py` compiles `work/edit_plan.json` into a fresh JianyingPro draft using `pyJianYingDraft >= 0.3.1`.

## Top-Level Fields

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `draft_name` | string | yes | Name shown in JianyingPro's draft list (replaces existing draft of same name; appends timestamp if locked). |
| `workspace` | string | no | Base directory for resolving relative paths (defaults to parent of `work/`). |
| `width` | int | no | Canvas width in px (default `1920`; use `1080` for vertical 9:16). |
| `height` | int | no | Canvas height in px (default `1080`; use `1920` for vertical 9:16). |
| `fps` | int | no | Timeline frame rate (default `30`, use `60` for smooth gaming clips). |
| `clips` | array | yes | Ordered list of video segments placed on the main video track. |
| `audio` | array | no | Optional BGM / voiceover segments placed on the audio track. |
| `subtitles` | array | no | Optional text/subtitle segments placed on the text track. |

## `clips[]` Item Fields

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `source` | string | yes | Path to video file (absolute or relative to `workspace`, e.g. `footage/clip1.mp4`). |
| `src_start` | float | no | Source trim start in seconds (default `0.0`). |
| `src_end` | float | yes | Source trim end in seconds (must be `<= duration_sec`). |
| `dst_start` | float | no | Timeline start in seconds. Omit to append right after the previous clip. |
| `dst_duration` | float | no | Timeline duration in seconds. Omit to compute `(src_end - src_start) / speed`. |
| `speed` | float | no | Playback speed multiplier (default `1.0`; e.g. `0.5` for slow-mo, `1.5` for fast). |
| `volume` | float | no | Clip audio volume `0.0`–`2.0` (default `1.0`; use `0.0` to mute game audio). |
| `transition` | string | no | Optional `pyJianYingDraft.TransitionType` enum member name (e.g. `叠化`, `闪黑`, `闪白`). |
| `transition_duration` | float | no | Optional transition duration in seconds (e.g. `0.3`). |

## `audio[]` Item Fields

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `source` | string | yes | Path to audio file (e.g. `audio/bgm.mp3`). |
| `src_start` | float | no | Start offset in source audio in seconds (default `0.0`). |
| `dst_start` | float | no | Timeline start in seconds (default `0.0`). |
| `dst_duration` | float | yes | Duration on timeline in seconds. |
| `speed` | float | no | Playback speed (default `1.0`). |
| `volume` | float | no | Volume `0.0`–`2.0` (default `0.6`). |
| `fade_in` | float | no | Fade-in duration in seconds. |
| `fade_out` | float | no | Fade-out duration in seconds. |

## `subtitles[]` Item Fields

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `text` | string | yes | Subtitle text content. |
| `start` | float | yes | Timeline start in seconds. |
| `end` | float | yes | Timeline end in seconds. |
| `color` | `[r, g, b]` | no | RGB floats `0.0`–`1.0` (default `[1.0, 1.0, 1.0]`; yellow `[1.0, 1.0, 0.0]`). |
| `size` | float | no | Font size (default `8.0`). |
| `y` | float | no | Vertical position `-1.0` (bottom) to `1.0` (top), default `-0.75`. |

## Example `edit_plan.json`

```json
{
  "draft_name": "Game_Highlight_Demo",
  "width": 1920,
  "height": 1080,
  "fps": 60,
  "clips": [
    {
      "source": "footage/match_01.mp4",
      "src_start": 12.5,
      "src_end": 16.0,
      "speed": 1.0,
      "volume": 0.4,
      "transition": "叠化",
      "transition_duration": 0.3
    },
    {
      "source": "footage/downloaded/trailer_clip.mp4",
      "src_start": 2.0,
      "src_end": 4.5,
      "speed": 0.5,
      "volume": 0.2
    }
  ],
  "audio": [
    {
      "source": "audio/bgm.mp3",
      "src_start": 15.0,
      "dst_start": 0.0,
      "dst_duration": 8.5,
      "volume": 0.75,
      "fade_in": 0.5,
      "fade_out": 1.0
    }
  ],
  "subtitles": [
    {
      "text": "这波操作直接拉满！",
      "start": 0.5,
      "end": 3.0,
      "color": [1.0, 1.0, 0.0],
      "size": 9.0,
      "y": -0.75
    }
  ]
}
```
