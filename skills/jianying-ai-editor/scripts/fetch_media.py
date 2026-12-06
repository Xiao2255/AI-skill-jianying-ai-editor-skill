import argparse
import re
import subprocess
import sys
from pathlib import Path


def resolve_target_dir(workspace: Path, target: str) -> Path:
    mapping = {
        "reference": workspace / "reference",
        "footage": workspace / "footage" / "downloaded",
        "audio": workspace / "audio",
    }
    out_dir = mapping[target]
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir


def load_urls(url: str | None, links_file: str | None) -> list[str]:
    urls: list[str] = []
    if url:
        urls.append(url.strip())
    if links_file:
        p = Path(links_file)
        if not p.exists():
            raise FileNotFoundError(f"Links file not found: {p}")
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = re.search(r"https?://\S+", line)
            if m:
                urls.append(m.group(0))
    return urls


def download_url(
    url: str,
    out_dir: Path,
    target: str,
    max_height: int | None = None,
    start: str | None = None,
    end: str | None = None,
    name: str | None = None,
) -> int:
    template = f"{name}.%(ext)s" if name else "%(title).60s_%(id)s.%(ext)s"
    out_tpl = str(out_dir / template)

    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--no-playlist",
        "--restrict-filenames",
        "-o", out_tpl,
    ]

    if target == "audio":
        cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "0"]
    else:
        height = max_height or (720 if target == "reference" else 1080)
        fmt = f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/best[height<={height}][ext=mp4]/best[height<={height}]/best"
        cmd += ["-f", fmt, "--merge-output-format", "mp4"]

    if start or end:
        s = start or "0"
        e = end or "inf"
        cmd += ["--download-sections", f"*{s}-{e}", "--force-keyframes-at-cuts"]

    cmd.append(url)
    print(f"Downloading ({target}) -> {out_dir}\n  URL: {url}")
    proc = subprocess.run(cmd)
    return proc.returncode


def main():
    parser = argparse.ArgumentParser(
        description="Download public reference videos, footage clips, or audio tracks via yt-dlp."
    )
    parser.add_argument("url", nargs="?", help="Single public video/audio URL to download")
    parser.add_argument(
        "--target",
        choices=["reference", "footage", "audio"],
        default="footage",
        help="Destination bucket: reference/, footage/downloaded/, or audio/",
    )
    parser.add_argument("--workspace", default=".", help="Workspace root directory (default: current directory)")
    parser.add_argument("--from-links", help="Path to a text file containing one URL per line (e.g. reference/links.txt)")
    parser.add_argument("--max-height", type=int, help="Max video height (default: 720 for reference, 1080 for footage)")
    parser.add_argument("--start", help="Optional clip start timestamp (e.g. 00:01:10 or 70)")
    parser.add_argument("--end", help="Optional clip end timestamp (e.g. 00:01:25 or 85)")
    parser.add_argument("--name", help="Optional custom output filename stem (without extension)")
    args = parser.parse_args()

    urls = load_urls(args.url, args.from_links)
    if not urls:
        parser.error("Provide a URL or --from-links <file>.")

    out_dir = resolve_target_dir(Path(args.workspace).resolve(), args.target)
    failed = 0
    for idx, u in enumerate(urls, 1):
        custom_name = f"{args.name}_{idx}" if (args.name and len(urls) > 1) else args.name
        rc = download_url(
            u,
            out_dir,
            args.target,
            max_height=args.max_height,
            start=args.start,
            end=args.end,
            name=custom_name,
        )
        if rc != 0:
            failed += 1
            print(f"FAILED ({rc}): {u}", file=sys.stderr)

    if failed:
        print(f"Completed with {failed}/{len(urls)} failure(s). Some platforms require login or block automated download.", file=sys.stderr)
        sys.exit(1)
    print(f"SUCCESS: Downloaded {len(urls)} item(s) to {out_dir}")


if __name__ == "__main__":
    main()
