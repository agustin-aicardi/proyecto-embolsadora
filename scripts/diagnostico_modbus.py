"""Run from repository root: python -m scripts.diagnostico_modbus --help."""
import argparse
import json
from pymodbus.client import ModbusTcpClient

from src.historian.tag_loader import load_tags
from src.historian.modbus_reader import read_tag


class TraceClient:
    def __init__(self, client):
        self.client = client
        self.raw = None
        self.error = None

    def _read(self, method, field, **kwargs):
        response = getattr(self.client, method)(**kwargs)
        self.raw = getattr(response, field, None)
        if response is not None and response.isError():
            self.error = str(response)
        return response

    def read_coils(self, **kwargs):
        return self._read("read_coils", "bits", **kwargs)

    def read_holding_registers(self, **kwargs):
        return self._read("read_holding_registers", "registers", **kwargs)


def main():
    parser = argparse.ArgumentParser(description="Read-only Modbus TCP diagnostic")
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, default=502)
    parser.add_argument("--tags", required=True)
    parser.add_argument("--tag", action="append", help="Select tag by name; repeat as needed")
    parser.add_argument("--timeout", type=float, default=3)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or not 0 < args.timeout <= 30:
        parser.error("Invalid port or timeout")
    tags = load_tags(args.tags)
    if args.tag:
        unknown = set(args.tag) - {tag.name for tag in tags}
        if unknown:
            parser.error("Unknown tags: " + ", ".join(sorted(unknown)))
        tags = [tag for tag in tags if tag.name in args.tag]
    client = ModbusTcpClient(host=args.host, port=args.port, timeout=args.timeout)
    failed = 0
    try:
        if not client.connect():
            print("Connection failed")
            return 2
        for tag in tags:
            trace = TraceClient(client)
            result = dict(tag=tag.name, address=tag.address, unit=tag.unit,
                          function=1 if tag.type == "bool" else 3,
                          type=tag.type, byteorder=tag.byteorder, scale=tag.scale)
            try:
                value = read_tag(trace, tag)
                result.update(raw=trace.raw, value=value, error=trace.error)
                if value is None:
                    failed += 1
                    result["error"] = trace.error or "Invalid or incomplete response"
            except Exception as exc:
                failed += 1
                result.update(raw=trace.raw, value=None, error=str(exc))
            print(json.dumps(result, allow_nan=False))
        print(f"Summary: {len(tags)-failed}/{len(tags)} successful")
        return 1 if failed else 0
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
