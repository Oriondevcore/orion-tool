import click
from rich.console import Console
from orion import clean, organize, profile, doctor

console = Console()

@click.group()
@click.version_option(version="0.1.0", prog_name="Orion Tool")
def main():
    pass


@main.command("clean")
@click.option("--apply", is_flag=True, help="Actually clean (default: dry-run)")
@click.option("--dirs", multiple=True, default=None, help="Directories to scan for duplicates")
def clean_(apply, dirs):
    """Scan and clean temp files, duplicates, and orphans."""
    if dirs:
        args = {"dirs": list(dirs), "dry_run": not apply}
    else:
        args = {"dry_run": not apply}
    result = clean.clean_main(args)
    return result


@main.command("organize")
@click.argument("target", default="", required=False)
@click.option("--apply", is_flag=True, help="Actually move files (default: dry-run)")
@click.option("--by-date", is_flag=True, help="Organize into year/month subfolders")
def organize_(target, apply, by_date):
    """Sort files into folders by type."""
    import platform
    if not target:
        if platform.system() == "Windows":
            import os
            target = os.path.join(os.environ.get("USERPROFILE", "C:\\"), "Downloads")
        else:
            from pathlib import Path
            target = str(Path.home() / "Downloads")

    args = {
        "target": target,
        "by_date": by_date,
        "dry_run": not apply,
    }
    result = organize.organize_main(args)
    return result


@main.command("profile")
@click.argument("profile_name", required=False, default="")
@click.option("--apply", is_flag=True, help="Actually apply profile (default: dry-run)")
def profile_(profile_name, apply):
    """Apply a system profile (DJ, dev, gaming, etc.)."""
    if not profile_name:
        profile_name = "list"
    args = {
        "profile": profile_name,
        "dry_run": not apply,
    }
    result = profile.profile_main(args)
    return result


@main.command("doctor")
def doctor_():
    """Show system health report."""
    result = doctor.doctor_main({})
    return result


if __name__ == "__main__":
    main()
