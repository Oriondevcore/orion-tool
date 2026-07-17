import subprocess
import platform
import shutil
from pathlib import Path
from orion.config import load_profile, list_profiles


def _cmd(*args, **kwargs):
    try:
        subprocess.run(args, capture_output=True, text=True, timeout=10, **kwargs)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass


def apply_profile(name: str, dry_run: bool = True) -> dict:
    profile = load_profile(name)
    system = platform.system()

    killed = []
    stopped = []
    action = "Would kill" if dry_run else "Killed"

    if system == "Linux":
        procs = profile.get("kill_processes", {}).get("linux", [])
        for pname in procs:
            if dry_run:
                killed.append(f"{action}: {pname}")
            else:
                _cmd("pkill", "-f", pname)
                killed.append(f"{pname}")

    elif system == "Windows":
        procs = profile.get("kill_processes", {}).get("windows", [])
        for pname in procs:
            if dry_run:
                killed.append(f"{action}: {pname}")
            else:
                _cmd("taskkill", "/F", "/IM", pname)
                killed.append(f"{pname}")

    services = profile.get("services_stop", {}).get(system.lower(), [])
    for sname in services:
        if dry_run:
            stopped.append(f"{action}: service {sname}")
        else:
            if system == "Windows":
                _cmd("net", "stop", sname)
            elif system == "Linux":
                _cmd("systemctl", "--user", "stop", sname)
            stopped.append(sname)

    if not dry_run:
        mem = profile.get("memory", {})
        if mem.get("clear_cache", False) and system == "Linux":
            _cmd("sync")
            with open("/proc/sys/vm/drop_caches", "w") as f:
                f.write("3\n")

    return {
        "profile": name,
        "description": profile.get("description", ""),
        "processes_killed": killed,
        "services_stopped": stopped,
        "dry_run": dry_run,
    }


def list_available() -> list[str]:
    return list_profiles()


def profile_main(args):
    name = args.get("profile", "")
    dry_run = args.get("dry_run", True)

    from rich.console import Console
    from rich.table import Table
    console = Console()

    if name == "list":
        profiles = list_available()
        table = Table(title="Available Profiles")
        table.add_column("Profile", style="cyan")
        table.add_column("Description", style="white")
        for p in profiles:
            try:
                data = load_profile(p)
                desc = data.get("description", "")
            except Exception:
                desc = ""
            table.add_row(p, desc)
        console.print(table)
        return {"profiles": profiles}

    if not name:
        console.print("[red]No profile specified. Use: orion profile <name>[/red]")
        return {"error": "no profile specified"}

    result = apply_profile(name, dry_run=dry_run)
    console.print(f"[bold]Profile:[/bold] {result['profile']}")
    console.print(f"  {result['description']}")

    for p in result["processes_killed"]:
        console.print(f"  [red]✕[/red] {p}")
    for s in result["services_stopped"]:
        console.print(f"  [yellow]◼[/yellow] {s}")

    if dry_run:
        console.print("\n[green]Dry run — no processes were killed. Run with --apply to execute.[/green]")
    else:
        console.print("\n[green]Profile applied![/green]")

    return result
