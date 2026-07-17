import shutil
from pathlib import Path

RULES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico", ".tiff"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"],
    "Audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"],
    "Documents": [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".ods", ".odp", ".txt", ".rtf", ".csv", ".md"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"],
    "Code": [".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".scss", ".json", ".xml", ".yaml", ".yml", ".toml", ".sh", ".bat", ".go", ".rs", ".c", ".cpp", ".h", ".java", ".sql", ".rb", ".php"],
    "Installers": [".exe", ".msi", ".deb", ".rpm", ".AppImage", ".dmg"],
    "Torrents": [".torrent"],
}


def organize_dir(target: Path, by_date: bool = False, dry_run: bool = True) -> dict:
    if not target.exists():
        return {"error": f"{target} does not exist"}

    moved = 0
    skipped = 0
    categories = {}

    for f in target.iterdir():
        if not f.is_file():
            continue

        ext = f.suffix.lower()
        dest_category = None

        for cat, exts in RULES.items():
            if ext in exts:
                dest_category = cat
                break

        if dest_category is None:
            dest_category = "Other"

        categories.setdefault(dest_category, 0)

        if by_date:
            try:
                mtime = f.stat().st_mtime
                from datetime import datetime
                year = datetime.fromtimestamp(mtime).strftime("%Y")
                month = datetime.fromtimestamp(mtime).strftime("%m")
                dest_dir = target / dest_category / year / month
            except Exception:
                dest_dir = target / dest_category
        else:
            dest_dir = target / dest_category

        if dry_run:
            categories[dest_category] += 1
            moved += 1
        else:
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_path = dest_dir / f.name
            try:
                shutil.move(str(f), str(dest_path))
                categories[dest_category] += 1
                moved += 1
            except shutil.Error:
                skipped += 1

    return {
        "target": str(target),
        "total_moved": moved,
        "total_skipped": skipped,
        "categories": categories,
        "dry_run": dry_run,
    }


def organize_main(args):
    target = Path(args.get("target", str(Path.home() / "Downloads")))
    by_date = args.get("by_date", False)
    dry_run = args.get("dry_run", True)

    from rich.console import Console
    console = Console()

    console.print(f"[bold]Organizing:[/bold] {target}")
    result = organize_dir(target, by_date=by_date, dry_run=dry_run)

    if "error" in result:
        console.print(f"[red]{result['error']}[/red]")
        return result

    for cat, count in sorted(result["categories"].items()):
        emoji = {"Images": "🖼", "Videos": "🎬", "Audio": "🎵", "Documents": "📄", "Archives": "🗜", "Code": "💻", "Installers": "📦", "Torrents": "🧲", "Other": "📁"}
        console.print(f"  {emoji.get(cat, '📁')} {cat}: {count} files")

    console.print(f"\n[bold yellow]Total: {result['total_moved']} files organized[/bold yellow]")

    if dry_run:
        console.print("\n[green]Dry run — no files moved. Run with --apply to organize.[/green]")
    else:
        console.print("[green]Done![/green]")

    return result
