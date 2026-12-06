# Jianying AI Video Editor Skill (`jianying-ai-editor`)

让 AI Agent 接管 **剪映专业版 (JianyingPro, Windows)** 的自动化剪辑 Skill：你只需要提供**参考视频（或链接）**和**素材（甚至零本地素材，让 AI 自己联网找公开预告/实机画面）**，AI 自动完成风格拆解、镜头筛选、时间线编排，并一键生成**剪映专业版 8.x 可直接打开微调的草稿**。

> 适用于 **Antigravity**，同时兼容 **Claude Code / Cursor / Codex / Gemini CLI** 等支持 `SKILL.md` 的 AI 编程助手。

---

## 核心特性

- **剪映 8.x 实测兼容**：基于 `pyJianYingDraft >= 0.3.1` 全新生成草稿（规避新版加密草稿不可修改问题；草稿被剪映占用锁定时自动追加时间戳防冲突）。
- **参考风格拆解**：自动用 `ffprobe` + `ffmpeg` 分析参考视频的分辨率、切镜时间戳、平均镜头时长（ASL）并生成轻量预览图。
- **支持链接 & 零本地素材**：内置 `yt-dlp` 封装脚本 `fetch_media.py`，支持仅给参考视频链接自动下载、按 `--start`/`--end` 定向截取公开视频片段，或提取音频作 BGM。
- **全自动目录约定**：`reference/`、`footage/`、`audio/`、`work/` 清晰分层，换任何 AI 都能一键上手。
- **防串味安全清理**：内置 `cleanup_workspace.py`，支持导出前安全清理（只清参考视频、中间文件和未用到的废片，保护剪映草稿不离线）和导出后一键清空工作区，避免旧素材/旧风格污染下一条视频。

---

## 环境要求 (Windows)

1. **剪映专业版 (JianyingPro)**（已实测支持 8.9 及 5.x 等版本）
2. **Python 3.10+**
3. **FFmpeg & FFprobe**（已加入系统 `PATH`）

---

## 快速安装

### 1. 克隆仓库并安装 Python 依赖

```powershell
git clone https://github.com/Xiao2255/AI-skill-jianying-ai-editor-skill.git
cd AI-skill-jianying-ai-editor-skill
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
```

### 2. 安装为全局 Skill（以 Antigravity 为例）

将 `skills\jianying-ai-editor` 复制到你的全局技能目录：

```powershell
# Antigravity 全局技能目录
Copy-Item -Recurse -Force ".\skills\jianying-ai-editor" "$env:USERPROFILE\.gemini\config\skills\jianying-ai-editor"
```

> 如果使用其他 Agent（如 Claude Code / Cursor），将 `skills\jianying-ai-editor` 复制到对应工具的 `skills/` 目录，或直接把 `skills/jianying-ai-editor/SKILL.md` 放进项目的 `.agents/skills/jianying-ai-editor/` 即可。

### 3. 准备你的剪辑工作区

在任意目录创建以下子文件夹（或直接运行一次 `scan_workspace.py`）：

```text
my-video-workspace/
├── reference/          # 放参考视频，或新建 links.txt 每行贴一个公开视频链接
├── footage/            # 放你的原始素材（AI 联网下载的素材自动存到 footage/downloaded/）
├── audio/              # 可选：放 BGM 或配音
└── work/               # AI 自动生成的清单、抽帧图和 edit_plan.json
```

> 默认自动读取 `%LOCALAPPDATA%\JianyingPro\User Data\Projects\com.lveditor.draft` 作为剪映草稿目录。如果你改过剪映草稿路径，可设置环境变量 `JIANYING_DRAFT_ROOT` 或运行 `build_draft.py --draft-root "<你的路径>"`。

---

## 开箱即用的提示词示例

### 场景 A：本地已有素材 + 参考视频
> 「用 `jianying-ai-editor` 技能，按 `reference/` 里的视频节奏和风格，把 `footage/` 里的素材剪成一个 30 秒的剪映草稿。」

### 场景 B：只有参考视频，素材让 AI 自己上网找
> 「请使用 `jianying-ai-editor` 技能帮我剪一条 30 秒的《游戏名》高燃混剪。参考视频已放在 `reference/`（或链接：`<URL>`），我本地没有素材，请你自己联网找公开的官方预告/实机画面下载到 `footage/downloaded/`，抽帧确认画面后生成剪映草稿。」

---

## 目录结构

```text
.
├── LICENSE
├── README.md
├── requirements.txt
└── skills/
    └── jianying-ai-editor/
        ├── SKILL.md                      # AI Agent 主指令文件
        ├── references/
        │   └── edit_plan_schema.md       # edit_plan.json 规范与示例
        └── scripts/
            ├── fetch_media.py            # yt-dlp 下载参考视频 / 定向截取素材 / 提取音频
            ├── scan_workspace.py         # 扫描物料、检测参考视频切镜、生成预览图
            ├── build_draft.py            # 将 edit_plan.json 编译为剪映专业版草稿
            └── cleanup_workspace.py      # 剪辑后安全清理参考视频、废片或导出后一键清空工作区
```

---

## 注意事项与免责声明

- 本工具仅调用公开命令行工具（`FFmpeg`、`yt-dlp`、`pyJianYingDraft`）辅助本地视频剪辑，不包含任何绕过登录、付费墙或反爬验证的功能。
- 如将成片公开发布，请确保所用视频与音乐素材符合版权及平台规范（优先使用官方公开宣传片、CC 协议或免版权素材）。

## License

MIT
