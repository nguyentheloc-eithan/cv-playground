# Model comparison

Measured on 25 December 2026 on a MacBook with an M5 chip and 24 GB of memory. All of it ran on this computer: no document was sent anywhere.

## The question and the rule for the answer

Which reader should turn a device document into a list of facts? The rule was set before testing:

1. A reader that invents facts is out.
2. Of the rest, the one that finds the most wins.
3. If a model does not clearly beat plain word rules, use no model.

## Test set

23 documents of 22 devices (one is a scanned copy of another): meters, drones, robots, cameras, lights, relays, motors, sensors, gateways. The answers were written by hand,
except long tables, which were copied by a separate small script and then checked. "Found" is the share of those answers the reader gave.
"Wrong" are items it gave that are not in the answers. "Invented" means the value is nowhere in the document. This is a weak test for short numbers: a random two-digit number is somewhere in the
document 60% of the time, a three-digit number 13%. A real number attached to the wrong thing counts as "wrong", not "invented".

The documents came in three rounds, and **a round counts as unseen only the first time**. After that its faults were used to improve the reader.

## Word rules, on documents seen for the first time

| Round | Documents | Found | Wrong | Invented |
|---|---|---|---|---|
| Second | 5 | 125 of 342, **37%** | 25 | 0 |
| Third | 9 | 288 of 433, **67%** | 42 | 0 |
| Third, without the OpenAPI file | 8 | 190 of 335, **57%** | 41 | 0 |

The second row was published as 125 of 418 (30%) until 1 January 2027. The saved log says 125 of 342. The answer key grew to 418 facts
later, and the reader of that day was not kept, so it cannot be scored again on the longer key.

The OpenAPI file is separate because it is made for machines and always reads perfectly.

Results swing a lot between documents: 96% on a power meter much like one seen before, 3% on a light whose tables are written in an unusual way.
**Expect something between a third and two thirds from a document of a new style**, and more from OpenAPI files and common register tables.

After improving on them, the same rules find 413 of 433 (95%) in the third round and 615 of 676 (91%) in the first two. That shows the known faults are fixed.
It does not predict the next document.

The score gives credit when the right protocol is anywhere in the list. The one the app then **chooses** is right for 22 of 23 documents (it takes a CAN motor driver
for CANopen), and the kind of device for 22 of 23. Both can be corrected by hand in the app.

The kind was right for 20 of 23 until the app also began to check which required functions of a kind it can find. That fixed a servo and a distance
sensor, both taken for lights because of their LEDs. The one still wrong is Zigbee2MQTT, a gateway taken for a sensor. The change was made while looking at
these same documents, so 22 of 23 shows that known faults are fixed, not how a new document will do.

## Local models

Models ran in llama.cpp (build b13710) and had to answer in a fixed JSON form. **No log of these runs was kept and the model file is no
longer on the computer, so this table could not be checked on 1 January 2027.** Treat it as unproven until it is measured again.

| Way of using a model | Tested on | Result |
|---|---|---|
| Qwen3.5-9B reads the whole document | 4 documents, then stopped | Worse than the rules on every one: 3 of 15 in one, with 6 wrong. 8 to 114 seconds each, and longer for a scan |
| Qwen3.5-9B names the columns of tables the rules cannot read | Second round, with the rules as they were at first contact, and one more document | 394 of 430, **92%**. 42 wrong, 2 invented (one misspelled type). About 10 seconds per table |
| Qwen3.5-9B names the columns | Third round, all 9 documents unseen, rules frozen | 383 of 433, **88%** (rules alone: 67%). 165 wrong (rules alone: 42), 0 invented. 295 seconds in total, rules alone 6 |
| Gemma 4 12B names the columns | Not finished | Not measured. It needs 7 GB and pushed this computer into heavy swapping while other programs ran |
| Qwen3.8-27B | Not run | Needs about 17 GB, too much next to other programs on 24 GB |

The jump to 92% comes from a few long register tables whose headings the rules did not know.

## Tables in PDF files and scans

The app uses PyMuPDF, and Tesseract for pages that are pictures. On a scanned copy of a meter manual it finds only 12 of 65 (18%), because the lines of the
table are lost. Docling and MinerU are the candidates to fix that. **Not compared yet.**

## Decision

- **Rules first.** They are fast (all 23 documents in about 16 seconds), always give the same answer, and reported no value that is missing from its document.
- **Qwen3.5-9B is optional**, only to name the columns of tables the rules cannot read. Code copies the values, so the model cannot make one up.
- **No model that reads whole documents.**

## Limits of this test

- One person chose the documents and wrote the answers and the rules. A second person should check them.
- Almost all documents are in English. Vietnamese and Chinese were not measured.
- 9 new documents are few. The next ones should come from real partners.

## Run it again

```bash
cd cores/document-analysis
.venv/bin/python -m evaluation.fetch                                   # downloads the public documents
.venv/bin/python -m evaluation.evaluate --reader rules --split dev     # also: --split held-out, --reader columns
```
