import copy
import json
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - dependency fallback
    yaml = None

ROOT_DIR = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT_DIR / "config" / "ppa.yaml"

DEFAULT_DATA = {
    "identity": {
        "goals": [],
        "principles": [],
        "working_style": [],
        "updated_at": "",
    },
    "projects": [],
    "decisions": [],
    "memories": [],
}


def _load_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        return {}

    content = CONFIG_PATH.read_text(encoding="utf-8")

    if yaml is not None:
        config = yaml.safe_load(content)
        return config if isinstance(config, dict) else {}

    config = {}
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue

        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip().strip("\"").strip("'")

        if value.isdigit():
            config[key] = int(value)
        else:
            config[key] = value

    return config if isinstance(config, dict) else {}


def get_data_dir() -> Path:
    config = _load_config()
    data_dir = config.get("data_dir", "data")

    path = Path(data_dir)
    if not path.is_absolute():
        path = ROOT_DIR / path

    path.mkdir(parents=True, exist_ok=True)
    return path


def _default_for(name: str) -> Any:
    return copy.deepcopy(DEFAULT_DATA.get(name, []))


def load(name: str) -> Any:
    path = get_data_dir() / f"{name}.json"
    if not path.exists():
        return _default_for(name)

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return _default_for(name)


def save(name: str, data: Any) -> None:
    path = get_data_dir() / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
