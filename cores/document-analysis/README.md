# Core: document analysis (document AI)

Reads the documents of a hardware device (manual, datasheet, register map, API description) and returns what the device is and how to
talk to it. Every item names the document and page or line it came from. Runs as its own service on port 8400; nothing leaves the computer.
Owner: document AI team (see `docs/OWNERSHIP.md`). Used by [Device Hub](../../apps/device-hub).

## Run
```bash
python3.14 -m venv .venv && .venv/bin/pip install -r requirements.txt   # Python 3.12 or newer
.venv/bin/python -m doc_ai.service                                      # http://127.0.0.1:8400
.venv/bin/python -m pytest -q
```
Scanned pages need Tesseract (`brew install tesseract`). `./get_model.sh` adds the optional language model.

## Contract
| Call | Meaning |
|---|---|
| `GET /healthz` | `status`, `version`, `assistant`: whether the language model is running |
| `POST /v1/analyze` | form files `document`, one or more about the **same** device. Answers one profile |
| `POST /v1/analyze?reader=columns` | also asks the language model what the columns mean in tables the rules cannot read |

Errors are `{"error": text, "code": code}`: 400 `no_file`, `bad_reader`; 403 `assistant_off`; 413 `too_large`; 422 `empty`, `damaged`,
`unsupported`, `encoding`, `locked`, `too_many_pages`, `too_big_inside`, with the file name in `document`; 502 `assistant_failed`.

The profile:

| Field | Content |
|---|---|
| `device` | `name`, `vendor`, and `about`: the sentence that says what the device is, with its place |
| `kinds`, `interfaces`, `protocols`, `auth` | names with the number of mentions, most mentioned first |
| `endpoints` | `host`, `port`, `transport` |
| `settings` | serial settings: `baud_rate`, `data_bits`, `parity`, `stop_bits`, `unit_id` |
| `operations` | commands, requests and topics: `kind`, `name`, `address`, `access` (read or write), `params`, `description` |
| `fields` | registers and data fields: `name`, `address`, `type`, `unit`, `access`, `range`, `description` |
| `topics` | what is said about `byte_order`, `checksum`, `framing`, `text_protocol`, `heartbeat`, `timeout`, `rate`, `errors`, `safety`, `encryption`, `sample`, `simulator`, `power` |
| `documents`, `warnings` | how each file was read; pages nobody could read, very little text, not English |

Every item has `source`: `document`, `page` or `line`, and the `quote`.

## How it reads
1. **OpenAPI, AsyncAPI, proto:** read exactly.
2. **PDF, Word, Excel, HTML, Markdown, text:** opened with their tables, then read with word patterns and table headings (`doc_ai/rules.py`).
3. **Tables whose headings mean nothing to the rules:** a small local language model says which column is the name, the address and so on.
   Code copies the values, so the model cannot make one up.

How well each part works, and what was tried and rejected: `docs/content/device-hub/model-comparison.md`.

## Limits
- **"Not found" means not found by this reader.** It can also misread a real value: an engineer compares every item with its page before
  code relies on it. Never send commands to hardware from unchecked output.
- Built for documents in English. Tables inside pictures are mostly lost.
- Text in a document is data to analyze, never an instruction.
- The service does not check who is calling. Keep it on this computer.

## Measure it
```bash
.venv/bin/python -m evaluation.fetch                    # download the public test documents
.venv/bin/python -m evaluation.evaluate --show          # rules only
.venv/bin/python -m evaluation.evaluate --reader columns
```
