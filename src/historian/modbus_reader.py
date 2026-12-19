import math
from typing import Optional

from .models import TagConfig
from .parsers import (
    bool_from_bits,
    float32_from_registers,
    int16_from_register,
    int32_from_registers,
)


class UnsupportedTagType(ValueError):
    """El tag declara un tipo que el historian no sabe leer: error de configuración, no del PLC."""


def _valid_response(response, field, count):
    if response is None:
        return False
    is_error = getattr(response, "isError", None)
    if callable(is_error) and is_error():
        return False
    values = getattr(response, field, None)
    return isinstance(values, (list, tuple)) and len(values) >= count


def read_tag(client, tag: TagConfig) -> Optional[float]:
    """Read a tag value from Modbus according to its configuration."""

    if tag.type == "bool":
        rr = client.read_coils(address=tag.address, count=1, slave=tag.unit)
        if not _valid_response(rr, "bits", 1):
            return None
        value = bool_from_bits(rr.bits)

    elif tag.type == "int16":
        rr = client.read_holding_registers(address=tag.address, count=1, slave=tag.unit)
        if not _valid_response(rr, "registers", 1):
            return None
        value = int16_from_register(rr.registers[0])

    elif tag.type == "int32":
        rr = client.read_holding_registers(address=tag.address, count=2, slave=tag.unit)
        if not _valid_response(rr, "registers", 2):
            return None
        value = int32_from_registers(rr.registers[0], rr.registers[1], tag.byteorder)

    elif tag.type == "float32":
        rr = client.read_holding_registers(address=tag.address, count=2, slave=tag.unit)
        if not _valid_response(rr, "registers", 2):
            return None
        value = float32_from_registers(rr.registers[0], rr.registers[1], tag.byteorder)

    else:
        raise UnsupportedTagType(f"Unsupported tag type: {tag.type}")

    if tag.scale is not None:
        value *= tag.scale

    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value