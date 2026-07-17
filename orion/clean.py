import os
import shutil
import hashlib
import platform
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

console = Console()

SYSTEM_TEMP_DIRS = {
    "Windows": [
        Path(os.environ.get("TEMP", "C:\\Windows\\Temp")),
        Path(os.environ.get("TMP", "C:\\Windows\\Temp")),
        Path(os.environ.get("LOCALAPPDATA", "C:\\Users\\Default\\AppData\\Local")) / "Temp",
    ],
    "Linux": [
        Path("/tmp"),
        Path.home() / ".cache",
        Path("/var/tmp"),
    ],
}


def get_temp_dirs() -> list[Path]:
    system = platform.system()
    dirs = SYSTEM_TEMP_DIRS.get(system, [])
    return [d for d in dirs if d.exists()]


def scan_temp(dry_run: bool = True) -> list[tuple[Path, int]]:
    results = []
    for d in get_temp_dirs():
        if not d.exists():
            continue
        for entry in d.iterdir():
            try:
                if entry.is_file():
                    size = entry.stat().st_size
                    results.append((entry, size))
                elif entry.is_dir():
                    size = sum(
                        f.stat().st_size for f in entry.rglob("*") if f.is_file()
                    )
                    results.append((entry, size))
            except (PermissionError, OSError):
                continue
    return results


def clean_temp(dry_run: bool = True) -> dict:
    entries = scan_temp(dry_run=False)
    total_files = 0
    total_bytes = 0

    for path, size in entries:
        try:
            if path.is_file():
                path.unlink()
                total_files += 1
            elif path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
                total_files += 1
            total_bytes += size
        except (PermissionError, OSError):
            continue

    return {"files_removed": total_files, "bytes_freed": total_bytes}


def find_duplicates(dirs: list[Path], dry_run: bool = True) -> dict:
    hashes = {}

    all_files = []
    for d in dirs:
        if d.exists():
            all_files.extend(d.rglob("*"))

    files = [f for f in all_files if f.is_file()]

    CHUNK_SIZE = 65536

    def hash_file(path: Path) -> tuple[str, int]:
        h = hashlib.sha256()
        try:
            with open(path, "rb") as f:
                while chunk := f.read(CHUNK_SIZE):
                    h.update(chunk)
            return (h.hexdigest(), path.stat().st_size)
        except (PermissionError, OSError):
            return (None, 0)

    duplicates = {}

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Scanning for duplicates...", total=len(files))
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {pool.submit(hash_file, f): f for f in files}
            for future in as_completed(futures):
                f = futures[future]
                try:
                    h, size = future.result()
                    if h:
                        key = (h, size)
                        if key in hashes:
                            duplicates.setdefault(key, []).append(str(f))
                            if str(f) not in duplicates[key]:
                                duplicates[key].append(str(f))
                        else:
                            hashes[key] = str(f)
                except Exception:
                    pass
                progress.advance(task)

    return duplicates


def find_orphans(base_dir: Path, max_days: int = 90) -> list[Path]:
    cutoff = time.time() - (max_days * 86400)
    orphans = []
    for f in base_dir.rglob("*"):
        if f.is_file():
            try:
                if f.stat().st_mtime < cutoff:
                    orphans.append(f)
            except (PermissionError, OSError):
                continue
    return orphans


def clean_main(args):
    dry_run = args.get("dry_run", True)
    dup_dirs = [Path(d) for d in args.get("dirs", [str(Path.home() / "Downloads")])]

    console.print("[bold]Scanning temp files...[/bold]")
    entries = scan_temp(dry_run=False)
    total_size = sum(s for _, s in entries)
    console.print(f"  Found {len(entries)} temp items ({total_size / 1024 / 1024:.1f} MB)")

    console.print("[bold]Scanning for duplicates...[/bold]")
    dups = find_duplicates(dup_dirs, dry_run=False)
    dup_count = sum(len(v) - 1 for v in dups.values())
    dup_space = sum(k[1] * (len(v) - 1) for k, v in dups.items())
    console.print(f"  Found {dup_count} duplicate files ({dup_space / 1024 / 1024:.1f} MB wasted)")

    orphans = find_orphans(dup_dirs[0] if dup_dirs else Path.home())
    orphan_size = sum(f.stat().st_size for f in orphans)
    console.print(f"  Found {len(orphans)} orphaned files ({orphan_size / 1024 / 1024:.1f} MB)")

    total_wasted = total_size + dup_space + orphan_size
    console.print(f"\n[bold yellow]Total reclaimable: {total_wasted / 1024 / 1024:.1f} MB[/bold yellow]")

    if dry_run:
        console.print("\n[green]Dry run — no files deleted. Run with --apply to clean.[/green]")
        return {
            "temp_items": len(entries),
            "temp_size_mb": round(total_size / 1024 / 1024, 1),
            "duplicates": dup_count,
            "duplicate_size_mb": round(dup_space / 1024 / 1024, 1),
            "orphans": len(orphans),
            "orphan_size_mb": round(orphan_size / 1024 / 1024, 1),
            "dry_run": True,
        }

    result = clean_temp(dry_run=False)
    console.print(f"[green]Removed {result['files_removed']} temp items ({result['bytes_freed'] / 1024 / 1024:.1f} MB)[/green]")

    removed_dups = 0
    removed_bytes = 0
    for (h, size), paths in dups.items():
        for p in paths[1:]:
            try:
                Path(p).unlink()
                removed_dups += 1
                removed_bytes += size
            except (PermissionError, OSError):
                continue
    console.print(f"[green]Removed {removed_dups} duplicates ({removed_bytes / 1024 / 1024:.1f} MB)[/green]")

    removed_orphans = 0
    removed_orphan_bytes = 0
    for f in orphans:
        try:
            orphan_size = f.stat().st_size
            f.unlink()
            removed_orphans += 1
            removed_orphan_bytes += orphan_size
        except (PermissionError, OSError):
            continue
    console.print(f"[green]Removed {removed_orphans} orphans ({removed_orphan_bytes / 1024 / 1024:.1f} MB)[/green]")

    return {
        "temp_removed": result["files_removed"],
        "temp_freed_mb": round(result["bytes_freed"] / 1024 / 1024, 1),
        "duplicates_removed": removed_dups,
        "duplicate_freed_mb": round(removed_bytes / 1024 / 1024, 1),
        "orphans_removed": removed_orphans,
        "orphan_freed_mb": round(removed_orphan_bytes / 1024 / 1024, 1),
        "dry_run": False,
    }
