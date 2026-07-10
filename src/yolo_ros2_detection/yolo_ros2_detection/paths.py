from pathlib import Path
import os


def workspace_root() -> Path:
    env_root = os.environ.get("ROS2_WS")
    if env_root:
        return Path(env_root).expanduser().resolve()

    current = Path(__file__).resolve()
    for parent in current.parents:
        if (parent / "src").is_dir() and (parent / "model_v8").is_dir():
            return parent

    return Path.cwd().resolve()


def workspace_path(*parts: str) -> Path:
    return workspace_root().joinpath(*parts)
