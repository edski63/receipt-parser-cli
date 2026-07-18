# receipt-parser-cli

Parse Ethereum-style transaction receipts from a JSON dump and report gas used and log counts.

```
python receipt_parser.py fixtures/receipts.json --failed-only
```

```
0x8f2a...c41d block=19442118 gas=51204 logs=3 status=failed
0x1b77...9e02 block=19442190 gas=23110 logs=0 status=failed
-- 2 receipts, 2 failed, 74314 gas, 3 logs
```

## How it works

`receipt_parser.py` reads a JSON file, converts the hex quantities `blockNumber`,
`status`, and `gasUsed` into integers, and counts the entries in each `logs`
array. A receipt whose `status` is `0` is reported as failed; any other value is
treated as a successful execution.

Rows are printed in file order, one line per receipt, followed by a summary line
with totals for the rows that survived filtering.

## Input format

The file may hold a bare list of records or an object with a `receipts` key:

```json
{
  "receipts": [
    {
      "transactionHash": "0x8f2a",
      "blockNumber": "0x128b2a6",
      "status": "0x0",
      "gasUsed": "0xc804",
      "logs": [{"address": "0x1"}, {"address": "0x2"}]
    }
  ]
}
```

`transactionHash`, `blockNumber`, and `status` are required. `gasUsed` defaults
to `0` and `logs` defaults to an empty list.

## Options

| Flag | Effect |
| --- | --- |
| `path` | JSON file with receipt records |
| `--failed-only` | keep only receipts with `status` 0 |
| `--db PATH` | mirror parsed rows into a sqlite database |
| `--json` | print rows and summary as a JSON document |

Exit codes: `0` on success, `2` when the file is unreadable or a record is
malformed.

## Storage

`store.py` creates a `receipts` table keyed by transaction hash. Saving the same
hash twice updates the existing row instead of appending a duplicate. The
helpers `failed()` and `total_gas()` answer the two questions this tool is
usually asked during incident review.

## Development and tests

```
python -m unittest discover -s tests -v
```

## Limitations

Dumps are read from local files only; nothing talks to an RPC endpoint. Log
payloads are counted but not persisted, so log topics have to be fetched
elsewhere when a failure needs deeper inspection.
