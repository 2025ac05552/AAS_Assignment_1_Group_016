import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def read_json(relative_path, default=None):
    path = PROJECT_ROOT / relative_path
    if not path.exists():
        if default is not None:
            return default
        raise FileNotFoundError(path)
    with path.open('r', encoding='utf-8-sig') as handle:
        return json.load(handle)


def write_json(relative_path, data):
    path = PROJECT_ROOT / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
    return path


def load_settings():
    return read_json('config/settings.json')
