import math
import yaml
from pathlib import Path
from typing import List

from .models import TagConfig


def load_tags(path: str) -> List[TagConfig]:
    path = Path(path)
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not isinstance(data, dict) or not isinstance(data.get("tags"), list) or not data["tags"]:
        raise ValueError("Expected a non-empty tags list")

    tags = []
    names = set()
    for index, entry in enumerate(data["tags"], 1):
        if not isinstance(entry, dict):
            raise ValueError(f"Tag {index}: expected a mapping")
        name = entry.get("name")
        kind = entry.get("type")
        address = entry.get("address")
        unit = entry.get("unit", 1)
        order = entry.get("byteorder", "big")
        scale = entry.get("scale")
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError(f"Tag {index}: invalid or duplicate name")
        if kind not in ("bool", "int16", "int32", "float32"):
            raise ValueError(f"{name}: unsupported type")
        width = 2 if kind in ("int32", "float32") else 1
        if type(address) is not int or not 0 <= address <= 65536 - width:
            raise ValueError(f"{name}: invalid address")
        if type(unit) is not int or not 0 <= unit <= 255:
            raise ValueError(f"{name}: invalid unit")
        if order not in ("big", "little"):
            raise ValueError(f"{name}: invalid byteorder")
        if scale is not None and (type(scale) not in (int, float) or not math.isfinite(scale)):
            raise ValueError(f"{name}: invalid scale")
        names.add(name)
        tags.append(TagConfig(name=name, type=kind, address=address,
                              unit=unit, byteorder=order, scale=scale))
    return tags
