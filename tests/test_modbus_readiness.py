from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import yaml

from src.historian.models import TagConfig
from src.historian.modbus_reader import read_tag
from src.historian.tag_loader import load_tags


@pytest.mark.parametrize("change", [
    {"address": -1}, {"address": 65535}, {"address": True},
    {"unit": 256}, {"type": "unknown"}, {"byteorder": "invalid"},
    {"scale": float("nan")}, {"name": ""},
])
def test_invalid_tag(tmp_path, change):
    entry = dict(name="peso", type="float32", address=20)
    entry.update(change)
    path = tmp_path / "tags.yaml"
    path.write_text(yaml.safe_dump({"tags": [entry]}))
    with pytest.raises(ValueError):
        load_tags(str(path))


def test_aliases_and_duplicate_names(tmp_path):
    path = tmp_path / "tags.yaml"
    entry = dict(name="peso", type="float32", address=20)
    path.write_text(yaml.safe_dump({"tags": [entry, dict(entry, name="pesoBruto")]}))
    assert len(load_tags(str(path))) == 2
    path.write_text(yaml.safe_dump({"tags": [entry, entry]}))
    with pytest.raises(ValueError):
        load_tags(str(path))


@pytest.mark.parametrize("response", [
    None, SimpleNamespace(registers=[]), SimpleNamespace(registers=[1]),
    SimpleNamespace(registers=[1, 2], isError=lambda: True),
    SimpleNamespace(registers=[0x7f80, 0]),
])
def test_invalid_float_response(response):
    client = Mock()
    client.read_holding_registers.return_value = response
    assert read_tag(client, TagConfig("peso", "float32", 20)) is None


def test_empty_coils():
    client = Mock()
    client.read_coils.return_value = SimpleNamespace(bits=[])
    assert read_tag(client, TagConfig("estado", "bool", 0)) is None


def test_zero_scale():
    client = Mock()
    client.read_holding_registers.return_value = SimpleNamespace(registers=[123])
    assert read_tag(client, TagConfig("count", "int16", 10, scale=0)) == 0
