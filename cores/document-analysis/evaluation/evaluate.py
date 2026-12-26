"""Measures a reader against answers written by hand.

    .venv/bin/python -m evaluation.evaluate --reader rules --split dev

found     share of the hand-written facts the reader reported
wrong     reported commands, values and addresses that the hand-written answer does not have
invented  of those, the ones whose words are nowhere in the document: the dangerous kind
"""
import argparse
import json
import re
import time
from pathlib import Path

import yaml

from doc_ai.assistant import Assistant
from doc_ai.documents import open_document
from doc_ai.engine import Engine, load_config

HERE = Path(__file__).parent


def flat(text):
    return re.sub(r"[^a-z0-9%]+", "", str(text).lower())


def number(address):
    m = re.search(r"0x([0-9a-f]+)|^([0-9a-f]{1,5})h$|(\d+)", str(address or "").lower().replace(" ", ""))
    return None if not m else int(m.group(1) or m.group(2), 16) if m.group(1) or m.group(2) else int(m.group(3))


UNITS = {"volts": "v", "volt": "v", "amps": "a", "amp": "a", "ampere": "a", "watts": "w", "watt": "w", "var": "var", "kvarh": "kvarh", "none": ""}


def unit(text):
    u = re.sub(r"\s", "", str(text or "").lower())
    return UNITS.get(u, u)


def judge(answer, got, text):
    """-> (facts expected, facts found, list of missed, list of wrong, list of invented)"""
    words, missed, wrong, invented, total, right = flat(text), [], [], [], 0, 0

    def expect(name, ok):
        nonlocal total, right
        total += 1
        right += bool(ok)
        if not ok:
            missed.append(name)

    def extra(kind, name, *shown):
        wrong.append(f"{kind}: {name}")
        if not all(flat(s) in words for s in shown if s):
            invented.append(f"{kind}: {name}")

    protocols = [p["name"] for p in got["protocols"]]
    if answer.get("protocol"):
        expect(f"protocol {answer['protocol']}", answer["protocol"] in protocols)
    elif protocols:
        extra("protocol", protocols[0], protocols[0])
    expect(f"kind {answer['kind']}", {k["name"] for k in got["kinds"][:2]} & set(answer["kind"]))
    ports = {e["port"] for e in got["endpoints"] if e["port"]}
    for p in answer.get("ports", []):
        expect(f"port {p}", p in ports)
    for p in ports - set(answer.get("ports", [])) - set(answer.get("also_right_ports", [])):
        extra("port", p, p)
    if answer.get("host"):
        expect("host", answer["host"] in {e["host"] for e in got["endpoints"]})
    for name, values in (answer.get("settings") or {}).items():
        have = {str(s["value"]).lower() for s in got["settings"] if s["name"] == name}
        for v in values:
            expect(f"{name} {v}", v in have)
        for v in have - set(values):
            extra(name, v, v)
    for a in answer.get("auth", []):
        expect(f"auth {a}", a in {x["name"] for x in got["auth"]})
    for t in answer.get("topics", []):
        expect(f"topic {t}", t in got["topics"])

    matched = set()
    names = [[str(o.get(k) or "").strip().strip("`\"“”'").lower() for k in ("name", "address")] for o in got["operations"]]
    for pattern in answer.get("operations", []):
        hits = {i for i, pair in enumerate(names) if any(re.fullmatch(pattern, n) for n in pair if n)}
        matched |= hits
        expect(f"command {pattern}", hits)
    for i, pair in enumerate(names):
        if i not in matched and not any(re.fullmatch(p, n) for p in answer.get("also_right", []) for n in pair if n):
            extra("command", " ".join(filter(None, dict.fromkeys(pair))), *pair)

    matched, fields = set(), got["fields"]
    for key, (name, u, type_) in (answer.get("fields") or {}).items():
        address = number(key.split()[0]) if key.startswith("0x") else None
        hits = [i for i, f in enumerate(fields) if (re.fullmatch(name, f["name"].lower().strip()) or flat(name) in flat(f["name"]) or flat(f["name"]) == flat(name))
                and (address is None or number(f.get("address")) == address) and i not in matched]
        matched |= set(hits[:1])
        expect(f"value {name} {key}", hits)
        if u:
            expect(f"unit of {name}", hits and unit(fields[hits[0]].get("unit")) == unit(u))
    if answer.get("fields") is not None or not answer.get("operations"):
        for i, f in enumerate(fields):
            if i not in matched and not any(re.fullmatch(p, f["name"].lower().strip()) for p in answer.get("also_right_fields", [])):
                extra("value", f"{f['name']} {f.get('address') or ''}".strip(), f["name"])
    return total, right, missed, wrong, invented


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reader", default="rules", choices=["rules", "model", "both", "columns"])
    parser.add_argument("--split", default="dev")
    parser.add_argument("--only")
    parser.add_argument("--label", help="name of the result file")
    parser.add_argument("--rejudge", help="score a saved result file again, without reading the documents")
    parser.add_argument("--show", action="store_true", help="list what was missed and wrong")
    args = parser.parse_args()
    cfg = load_config()
    engine = Engine(cfg, Assistant(cfg["assistant"]) if args.reader != "rules" else None)
    totals, rows = [0] * 4, []
    saved = {r["document"]: r for r in json.loads((HERE / "results" / f"{args.rejudge}.json").read_text())} if args.rejudge else None
    for path in sorted((HERE / "answers").glob("*.yaml")):
        answer = yaml.safe_load(path.read_text())
        if answer["split"] != args.split or (args.only and path.stem not in args.only.split(",")):
            continue
        file = next((HERE / "documents").glob(f"{path.stem}.*"), None)
        if not file:
            print(f"{path.stem:22} no document: run evaluation/fetch.py")
            continue
        if saved is not None and path.stem not in saved:
            continue
        data, started = file.read_bytes(), time.time()
        if args.rejudge:
            got, seconds = saved[path.stem]["profile"], saved[path.stem]["seconds"]
        else:
            got = engine.analyze([(file.name, data)], args.reader)
            seconds = time.time() - started
        total, right, missed, wrong, invented = judge(answer, got, open_document(file.name, data).text)
        for i, v in enumerate((total, right, len(wrong), len(invented))):
            totals[i] += v
        rows.append({"profile": got, "document": path.stem, "facts": total, "found": right, "wrong": wrong, "invented": invented, "missed": missed, "seconds": round(seconds, 1)})
        print(f"{path.stem:22} found {right:3}/{total:<3} {right / total:4.0%}  wrong {len(wrong):3}  invented {len(invented):2}  {seconds:6.1f} s", flush=True)
        if args.show:
            print("    missed  ", missed[:12], "\n    wrong   ", wrong[:12], "\n    invented", invented[:12])
    if rows:
        print(f"{'ALL':22} found {totals[1]:3}/{totals[0]:<3} {totals[1] / totals[0]:4.0%}  wrong {totals[2]:3}  invented {totals[3]:2}  {sum(r['seconds'] for r in rows):6.1f} s")
        (HERE / "results").mkdir(exist_ok=True)
        (HERE / "results" / f"{args.label or args.reader}-{args.split}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
