import os
import platform
import shutil
import subprocess
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.progress import BarColumn, Progress, TextColumn

console = Console()


def get_disk_usage() -> list[dict]:
    drives = []
    system = platform.system()

    if system == "Linux":
        try:
            result = subprocess.run(
                ["df", "-B1", "--exclude-type=tmpfs", "--exclude-type=devtmpfs"],
                capture_output=True, text=True, timeout=10
            )
            lines = result.stdout.strip().split("\n")[1:]
            for line in lines:
                parts = line.split()
                if len(parts) >= 6:
                    drives.append({
                        "mount": parts[5],
                        "total": int(parts[1]),
                        "used": int(parts[2]),
                        "free": int(parts[3]),
                        "percent": parts[4],
                    })
        except Exception:
            pass

    elif system == "Windows":
        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            path = f"{letter}:\\"
            try:
                total, used, free = shutil.disk_usage(path)
                drives.append({
                    "mount": path,
                    "total": total,
                    "used": used,
                    "free": free,
                    "percent": f"{used * 100 // total}%",
                })
            except Exception:
                pass

    return drives


def get_process_summary() -> list[dict]:
    system = platform.system()
    procs = []

    try:
        if system == "Linux":
            result = subprocess.run(
                ["ps", "aux", "--sort=-%mem"],
                capture_output=True, text=True, timeout=10
            )
            lines = result.stdout.strip().split("\n")[1:16]
            for line in lines:
                parts = line.split(None, 10)
                if len(parts) >= 11:
                    procs.append({
                        "user": parts[0],
                        "pid": parts[1],
                        "cpu": parts[2],
                        "mem": parts[3],
                        "name": parts[10][:40],
                    })
        elif system == "Windows":
            result = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True, text=True, timeout=10
            )
            for line in result.stdout.strip().split("\n")[:15]:
                parts = line.strip('"').split('","')
                if len(parts) >= 4:
                    procs.append({
                        "name": parts[0],
                        "pid": parts[1],
                        "mem": parts[3],
                    })
    except Exception:
        pass

    return procs


def doctor_main(args):
    console.print("[bold]Orion System Report[/bold]\n")

    console.print("[bold underline]Disk Usage[/bold underline]")
    drives = get_disk_usage()
    for d in drives:
        total_gb = d["total"] / (1024**3)
        used_gb = d["used"] / (1024**3)
        free_gb = d["free"] / (1024**3)
        pct = d["used"] * 100 // d["total"]
        bar_len = 30
        filled = int(bar_len * pct / 100)
        bar = "█" * filled + "░" * (bar_len - filled)
        label = f"{d['mount']}"
        console.print(f"  {label:<12} [{bar}] {used_gb:.0f}/{total_gb:.0f} GB ({pct}%)")

    console.print()
    console.print("[bold underline]Top Processes (by memory)[/bold underline]")
    procs = get_process_summary()
    table = Table(show_header=True, header_style="bold cyan")
    if platform.system() == "Linux":
        table.add_column("PID")
        table.add_column("Name", width=40)
        table.add_column("CPU%")
        table.add_column("MEM%")
        for p in procs[:10]:
            table.add_row(p["pid"], p["name"][:40], p["cpu"], p["mem"])
    else:
        table.add_column("PID")
        table.add_column("Name", width=40)
        table.add_column("Memory")
        for p in procs[:10]:
            table.add_row(p["pid"], p["name"][:40], p["mem"])
    console.print(table)

    console.print()
    console.print(f"[dim]System: {platform.system()} {platform.release()}[/dim]")

    return {"drives": drives, "processes": procs[:10]}
