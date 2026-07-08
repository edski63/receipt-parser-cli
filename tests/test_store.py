import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from receipt_parser import Receipt
from store import open_store


def make(tx_hash, status=1, gas_used=21000, logs=0, block=10):
    return Receipt(
        tx_hash=tx_hash,
        block_number=block,
        status=status,
        gas_used=gas_used,
        log_count=logs,
    )


class ReceiptStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "receipts.sqlite3"

    def test_save_and_reload(self):
        with open_store(self.path) as store:
            self.assertEqual(store.save([make("0x1"), make("0x2", status=0)]), 2)
        with open_store(self.path) as store:
            self.assertEqual(store.count(), 2)
            self.assertEqual([row.tx_hash for row in store.failed()], ["0x2"])

    def test_repeated_save_updates_row(self):
        with open_store(self.path) as store:
            store.save([make("0x1", gas_used=100)])
            store.save([make("0x1", gas_used=250)])
            self.assertEqual(store.count(), 1)
            self.assertEqual(store.total_gas(), 250)


if __name__ == "__main__":
    unittest.main()
