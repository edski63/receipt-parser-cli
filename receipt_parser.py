"""Parse transaction receipts from JSON dumps and report gas and log counts."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence

from store import open_store

HEX_PREFIXES = ("0x", "0X")


class ReceiptError(ValueError):
    """Raised when a receipt record is malformed or incomplete."""


@dataclass(frozen=True)
class Receipt:
    tx_hash: str
    block_number: int
    status: int
    gas_used: int
    log_count: int

    @property
    def failed(self) -> bool:
        return self.status == 0


def as_int(value: Any, field: str) -> int:
    if isinstance(value, bool):
        raise ReceiptError(f"field {field!r} must not be a boolean")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        for prefix in HEX_PREFIXES:
            if text.startswith(prefix):
                text = text[len(prefix) :]
                break
        try:
            return int(text, 16)
        except ValueError as exc:
            raise ReceiptError(f"field {field!r} is not a number: {value!r}") from exc
    raise ReceiptError(f"field {field!r} has unsupported type {type(value).__name__}")


def parse_receipt(raw: dict) -> Receipt:
    if not isinstance(raw, dict):
        raise ReceiptError("receipt record must be an object")
    missing = [name for name in ("transactionHash", "blockNumber", "status") if name not in raw]
    if missing:
        raise ReceiptError(f"missing field {missing[0]!r}")
    logs = raw.get("logs") or []
    if not isinstance(logs, list):
        raise ReceiptError("field 'logs' must be a list")
    return Receipt(
        tx_hash=str(raw["transactionHash"]),
        block_number=as_int(raw["blockNumber"], "blockNumber"),
        status=as_int(raw["status"], "status"),
        gas_used=as_int(raw.get("gasUsed", 0), "gasUsed"),
        log_count=len(logs),
    )


def parse_many(records: Iterable[dict]) -> list[Receipt]:
    return [parse_receipt(record) for record in records]


def load_file(path: Path) -> list[Receipt]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        payload = payload.get("receipts", [])
    if not isinstance(payload, list):
        raise ReceiptError("top-level JSON must be a list or an object with 'receipts'")
    return parse_many(payload)


def filter_failed(receipts: Sequence[Receipt]) -> list[Receipt]:
    return [receipt for receipt in receipts if receipt.failed]


def summarize(receipts: Sequence[Receipt]) -> dict[str, int]:
    return {
        "receipts": len(receipts),
        "failed": sum(1 for receipt in receipts if receipt.failed),
        "gas_used": sum(receipt.gas_used for receipt in receipts),
        "logs": sum(receipt.log_count for receipt in receipts),
    }


def format_row(receipt: Receipt) -> str:
    state = "failed" if receipt.failed else "ok"
    return (
        f"{receipt.tx_hash} block={receipt.block_number} "
        f"gas={receipt.gas_used} logs={receipt.log_count} status={state}"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="receipt",
        description="Summarize gas used and log counts for transaction receipts.",
    )
    parser.add_argument("path", type=Path, help="JSON file holding receipt records")
    parser.add_argument("--failed-only", action="store_true", help="keep status 0 receipts only")
    parser.add_argument("--db", type=Path, help="mirror parsed rows into a sqlite database")
    parser.add_argument("--json", action="store_true", help="print rows and summary as JSON")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        receipts = load_file(args.path)
    except (OSError, json.JSONDecodeError, ReceiptError) as exc:
        print(f"receipt: {exc}", file=sys.stderr)
        return 2
    if args.failed_only:
        receipts = filter_failed(receipts)
    if args.db is not None:
        with open_store(args.db) as store:
            store.save(receipts)
    if args.json:
        payload = {"summary": summarize(receipts), "rows": [asdict(r) for r in receipts]}
        print(json.dumps(payload, indent=2))
        return 0
    for receipt in receipts:
        print(format_row(receipt))
    summary = summarize(receipts)
    print(
        f"-- {summary['receipts']} receipts, {summary['failed']} failed, "
        f"{summary['gas_used']} gas, {summary['logs']} logs"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
