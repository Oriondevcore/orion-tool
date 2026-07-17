from pathlib import Path
import tomllib

DEFAULT_PROFILES_DIR = Path(__file__).parent.parent / "profiles"


def load_profile(name: str, profiles_dir: Path = None) -> dict:
    if profiles_dir is None:
        profiles_dir = DEFAULT_PROFILES_DIR
    path = profiles_dir / f"{name}.toml"
    if not path.exists():
        raise FileNotFoundError(f"Profile '{name}' not found at {path}")
    with open(path, "rb") as f:
        return tomllib.load(f)


def list_profiles(profiles_dir: Path = None) -> list[str]:
    if profiles_dir is None:
        profiles_dir = DEFAULT_PROFILES_DIR
    return sorted(p.stem for p in profiles_dir.glob("*.toml"))
