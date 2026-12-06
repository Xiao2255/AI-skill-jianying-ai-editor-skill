import argparse
import json
import shutil
from pathlib import Path

LINKS_TEMPLATE = (
    "# 如果参考视频只有链接，直接粘贴在下面（每行一个公开视频链接，# 开头为注释）\n"
    "# 示例：\n"
    "# https://www.bilibili.com/video/BVxxxxxxxxx\n"
)


def collect_referenced_paths(ws: Path, plan_path: Path) -> set[Path]:
    refs: set[Path] = set()
    if not plan_path.exists():
        return refs
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    except Exception:
        return refs

    base_dir = Path(plan["workspace"]) if plan.get("workspace") else ws
    for key in ("clips", "audio"):
        for item in plan.get(key, []):
            src = item.get("source")
            if not src:
                continue
            p = Path(src)
            resolved = p.resolve() if p.is_absolute() else (base_dir / p).resolve()
            refs.add(resolved)
    return refs


def remove_path(p: Path, dry_run: bool) -> None:
    if dry_run:
        print(f"[DRY-RUN] Would remove: {p}")
        return
    if p.is_dir():
        shutil.rmtree(p, ignore_errors=True)
    elif p.exists():
        p.unlink()


def clean_dir(folder: Path, keep_paths: set[Path], dry_run: bool, keep_names: set[str] | None = None) -> int:
    if not folder.exists():
        return 0
    keep_names = keep_names or set()
    removed = 0
    for p in sorted(folder.rglob("*"), reverse=True):
        if p.name in keep_names:
            continue
        if p.is_file():
            if p.resolve() in keep_paths:
                continue
            remove_path(p, dry_run)
            removed += 1
        elif p.is_dir():
            if not dry_run and not any(p.iterdir()):
                # Keep standard downloaded subfolder
                if p.name != "downloaded":
                    p.rmdir()
    return removed


def main():
    parser = argparse.ArgumentParser(
        description="Clean up temporary reference videos, footage, audio, and work files after editing."
    )
    parser.add_argument("--workspace", default=".", help="Workspace root directory (default: current directory)")
    parser.add_argument(
        "--mode",
        choices=["safe", "all"],
        default="safe",
        help=(
            "'safe' (default): deletes reference/, work/, and unused footage/audio while keeping files "
            "still referenced by the current Jianying draft. "
            "'all': deletes ALL files in reference/, footage/, audio/, work/ (use ONLY after exporting in JianyingPro)."
        ),
    )
    parser.add_argument(
        "--confirm-exported",
        action="store_true",
        help="Required with --mode all to confirm you have already exported the video in JianyingPro.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Preview files to delete without actually deleting them")
    args = parser.parse_args()

    ws = Path(args.workspace).resolve()
    if args.mode == "all" and not args.confirm_exported:
        parser.error(
            "--mode all will delete footage/ and audio/ referenced by Jianying drafts (causing 'Media Offline' if not exported yet). "
            "Pass --confirm-exported once the user confirms export is done, or use --mode safe."
        )

    plan_path = ws / "work" / "edit_plan.json"
    keep_paths = set() if args.mode == "all" else collect_referenced_paths(ws, plan_path)

    total = 0
    # reference/ is never referenced by JianyingPro drafts
    total += clean_dir(ws / "reference", set(), args.dry_run, keep_names={"links.txt"})
    links_file = ws / "reference" / "links.txt"
    if links_file.exists():
        if args.dry_run:
            print(f"[DRY-RUN] Would reset: {links_file}")
        else:
            links_file.write_text(LINKS_TEMPLATE, encoding="utf-8")

    total += clean_dir(ws / "footage", keep_paths, args.dry_run)
    total += clean_dir(ws / "audio", keep_paths, args.dry_run)
    total += clean_dir(ws / "work", set(), args.dry_run)

    # Ensure standard folders remain intact
    for sub in ("reference", "footage", "footage/downloaded", "audio", "work"):
        (ws / sub).mkdir(parents=True, exist_ok=True)

    action = "Would remove" if args.dry_run else "Removed"
    print(f"SUCCESS ({args.mode}): {action} {total} file(s). Kept {len(keep_paths)} referenced media file(s).")


if __name__ == "__main__":
    main()
