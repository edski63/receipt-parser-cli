import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from receipt_parser import ReceiptError, as_int, filter_failed, parse_receipt, summarize


def sample(**overrides):
    record = {
        "transactionHash": "0xabc",
        "blockNumber": "0x12ab34",
        "status": "0x1",
        "gasUsed": "0xc350",
        "logs": [{"index": 0}, {"index": 1}],
    }
    record.update(overrides)
    return record


class ParseReceiptTest(unittest.TestCase):
    def test_hex_quantities_are_converted(self):
        receipt = parse_receipt(sample())
        self.assertEqual(receipt.block_number, 0x12AB34)
        self.assertEqual(receipt.gas_used, 50000)
        self.assertEqual(receipt.log_count, 2)
        self.assertFalse(receipt.failed)

    def test_integer_quantities_are_accepted(self):
        receipt = parse_receipt(sample(blockNumber=7, status=0, gasUsed=21000))
        self.assertEqual(receipt.block_number, 7)
        self.assertTrue(receipt.failed)

    def test_missing_field_is_reported(self):
        record = sample()
        del record["status"]
        with self.assertRaises(ReceiptError):
            parse_receipt(record)

    def test_non_list_logs_rejected(self):
        with self.assertRaises(ReceiptError):
            parse_receipt(sample(logs="nope"))

    def test_uppercase_prefix_is_accepted(self):
        self.assertEqual(as_int("0X1F", "status"), 31)
        self.assertEqual(parse_receipt(sample(gasUsed="0X5208")).gas_used, 21000)

    def test_boolean_quantity_rejected(self):
        with self.assertRaises(ReceiptError):
            parse_receipt(sample(status=True))


class SummaryTest(unittest.TestCase):
    def test_totals_and_failed_filter(self):
        receipts = [
            parse_receipt(sample(transactionHash="0x1")),
            parse_receipt(sample(transactionHash="0x2", status="0x0", gasUsed="0x5208")),
        ]
        summary = summarize(receipts)
        self.assertEqual(summary["receipts"], 2)
        self.assertEqual(summary["failed"], 1)
        self.assertEqual(summary["gas_used"], 71000)
        self.assertEqual([r.tx_hash for r in filter_failed(receipts)], ["0x2"])


if __name__ == "__main__":
    unittest.main()
