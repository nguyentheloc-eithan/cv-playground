import io
import json
from pathlib import Path

import openpyxl
import pymupdf
import pytest

from doc_ai import rules
from doc_ai.assistant import Assistant
from doc_ai.documents import DocumentError, Page, Table, open_document
from doc_ai.engine import Engine, load_config
from doc_ai.service import create_app

SAMPLES = Path(__file__).parents[3] / "apps" / "device-hub" / "samples"


def analyze(name, text, assistant=None, reader="rules"):
    return Engine(load_config(), assistant).analyze([(name, text.encode() if isinstance(text, str) else text)], reader)


def names(items):
    return [i["name"] for i in items]


def pdf(rows=None, text=""):
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 50), text or "Register map of the meter, Modbus RTU")
    for r, row in enumerate(rows or []):
        for c, cell in enumerate(row):
            box = pymupdf.Rect(50 + c * 120, 80 + r * 24, 170 + c * 120, 104 + r * 24)
            page.draw_rect(box)
            page.insert_text((box.x0 + 4, box.y0 + 16), cell, fontsize=9)
    return doc.tobytes()


def test_openapi_is_read_exactly():
    got = analyze("api.yaml", (SAMPLES / "gate-lock-openapi.yaml").read_text())
    assert names(got["operations"]) == ["getLockState", "unlock", "lock", "listEvents"]
    assert got["auth"][0]["name"] == "bearer" and got["protocols"][0]["name"] == "http"
    assert got["documents"][0]["reader"] == "exact"


def test_binary_protocol_in_markdown():
    got = analyze("icd.md", (SAMPLES / "pan-tilt-icd.md").read_text())
    assert {"MOVE_ABS", "STOP", "GET_STATUS"} <= set(names(got["operations"]))
    assert got["endpoints"][0]["port"] == 5005
    assert {"checksum", "byte_order", "framing"} <= set(got["topics"])


def test_brochure_gives_nothing_to_work_with():
    got = analyze("b.txt", (SAMPLES / "air-sensor-brochure.txt").read_text())
    assert not got["operations"] and not got["protocols"] and not got["endpoints"]


def test_register_table_in_a_pdf_names_the_page():
    got = analyze("m.pdf", pdf([["Address", "Parameter", "Unit", "Type"], ["0x0000", "Voltage", "V", "float"], ["0x0006", "Current", "A", "float"]]))
    first = got["fields"][0]
    assert (first["name"], first["address"], first["unit"], first["type"], first["source"]["page"]) == ("Voltage", "0x0000", "V", "float", 1)


def test_what_a_document_denies_is_not_reported():
    got = analyze("a.txt", "The device does not support MQTT. It is controlled over Modbus TCP on port 502.")
    assert names(got["protocols"]) == ["modbus_tcp"]


def test_one_address_with_two_methods():
    got = analyze("a.md", "REST API\n\nEndpoint | Method | Summary\n- | - | -\n/meters | GET | list\n | POST | add\n")
    assert [o["address"] for o in got["operations"]] == ["GET /meters", "POST /meters"]


def test_topics_written_as_headings():
    got = analyze("a.md", "MQTT\n\n### `cam/available`\nonline or offline\n\n### `cam/ptz/set`\nmove\n")
    assert names(got["operations"]) == ["cam/available", "cam/ptz/set"]


def test_a_register_number_is_not_a_speed_or_port():
    got = analyze("a.md", "| Address | Parameter | Type |\n|---|---|---|\n| 40029 | Baud rate | float |\n\nConnector (RJ45) port, Modbus RTU")
    assert not got["settings"] and not got["endpoints"]


def test_worked_examples_in_bytes_are_commands():
    got = analyze("ptz.txt", "Pelco-D over RS485\nPan left at high speed: FF 01 00 04 3F 00 44\nSend code: 01 05 00 00 FF 00 8C 3A\n")
    assert [(o["name"], o["address"]) for o in got["operations"]] == [("Pan left at high speed", "FF 01 00 04 3F 00 44")]


def test_speeds_in_a_table_are_settings_not_commands():
    got = analyze("servo.md", "# Servo, RS485\n\n| Value | Baud Rate | Margin of error |\n|---|---|---|\n| 2 | 115,200 [bps] | 0.000 |\n| 1 | 57,600 [bps] | 0.000 |\n")
    assert [s["value"] for s in got["settings"]] == ["115200", "57600"] and not got["operations"]


def test_json_keys_routes_and_no_login():
    got = analyze("light.md", "# Light, HTTP JSON API\nThe light does not require authentication.\ncurl --request GET 'http://10.0.0.5:9123/api/lights'\n\n"
                  "| JSON key | Value range | Description |\n|---|---|---|\n| transition | 0 to 65535 | Length of the fade |\n\n| Route | Contents |\n|---|---|\n| /json/state | The state |\n")
    assert names(got["auth"]) == ["none"] and names(got["fields"]) == ["transition"]
    assert {o["address"] or o["name"] for o in got["operations"]} == {"GET /api/lights", "/json/state"}


def test_register_map_without_types():
    got = analyze("chip.md", "# Chip, I2C\n\n| Register name | Address | bit7 | bit0 |\n|---|---|---|---|\n| ctrl_meas | 0xF4 | x | x |\n| config | 0xF5 | x | x |\n")
    assert [(f["name"], f["address"]) for f in got["fields"]] == [("ctrl_meas", "0xF4"), ("config", "0xF5")] and not got["operations"]


def test_the_defining_sentence_beats_the_word_count():
    got = analyze("guide.md", "# Falcon-7 RF Decoder\n\nCopyright 2026. The copyright owner is not liable.\n\nThe Falcon-7 is a passive radio drone decoder. It reports each drone it hears.\n\n" + "A drone, a drone and a drone.\n" * 9)
    assert got["kinds"][0]["name"] == "drone_detector" and got["device"]["vendor"] is None
    assert got["device"]["about"]["text"].startswith("The Falcon-7 is a passive radio drone decoder. It reports")


def test_topics_and_json_samples_of_a_pdf_table_with_few_lines():
    doc = pymupdf.open()
    page = doc.new_page()
    rows = [("Topic", "Direction", "Use"), ("site/devices/", "You receive", "State of the unit"), ("ID/status", "", ""), ("site/devices/ID/cmd", "You publish", "Send a command")]
    for i, row in enumerate(rows):
        for x, text in zip((60, 220, 320), row):
            page.insert_text((x, 100 + i * 20), text, fontsize=10)
    for y in (86, 106, 170):
        page.draw_line((58, y), (450, y))
    page.insert_text((60, 220), '{"state": "READY", "speed": 8.5}')
    page.insert_text((60, 60), "Messages over MQTT")
    got = analyze("unit.pdf", doc.tobytes())
    assert [(o["name"], o["access"]) for o in got["operations"]] == [("site/devices/ID/status", "read"), ("site/devices/ID/cmd", "write")]
    assert [(f["name"], f["type"]) for f in got["fields"]] == [("state", "string"), ("speed", "float")]


def test_spreadsheet():
    book = openpyxl.Workbook()
    for row in (["Register", "Name", "Type", "Unit"], [100, "Flow", "uint16", "l/min"]):
        book.active.append(row)
    data = io.BytesIO()
    book.save(data)
    assert analyze("map.xlsx", data.getvalue())["fields"][0]["unit"] == "l/min"


@pytest.mark.parametrize("name,data,code", [("a.pdf", b"", "empty"), ("a.pdf", b"%PDF-1.7 broken", "damaged"), ("a.docx", b"not a zip", "damaged"), ("a.bin", bytes(range(256)) * 9, None)])
def test_bad_files_have_a_code(name, data, code):
    with pytest.raises(DocumentError) as e:
        open_document(name, data)
    assert e.value.code == code if code else e.value.code in ("unsupported", "encoding")


# The language model: a stand-in answers, so these run without one.

class Said(Assistant):
    def __init__(self, answer):
        super().__init__({"url": "http://127.0.0.1:1", "piece_characters": 14000, "timeout_seconds": 1})
        self.answer = answer

    def _post(self, *_):
        return self.answer


ODD = Table([["No.", "Wert", "Einheit", "Adr"], ["1", "Spannung", "V", "0x10"], ["2", "Strom", "A", "0x12"]])


def test_model_names_the_columns_and_code_copies_the_values():
    got = Said({"content": "registers_or_data_fields", "header_rows": 1, "name": 1, "unit": 2, "address": 3}).columns(ODD)
    assert got == {"kind": "field", "columns": {"name": 1, "unit": 2, "address": 3}, "header_rows": 1}


def test_a_column_that_does_not_look_right_is_refused():
    got = Said({"content": "registers_or_data_fields", "header_rows": 1, "name": 1, "address": 3, "type": 1, "unit": 0, "access": 99}).columns(ODD)
    assert got["columns"] == {"name": 1, "address": 3}


@pytest.mark.parametrize("answer", [None, {"content": "something_else", "header_rows": 1, "name": 1}, {"content": "registers_or_data_fields", "header_rows": 9, "name": 1, "address": 3},
                                    {"content": "commands_or_requests", "header_rows": 1, "name": None}])
def test_a_useless_answer_changes_nothing(answer):
    assert Said(answer).columns(ODD) is None


def test_the_model_is_asked_only_about_tables_the_rules_cannot_read():
    asked = []
    doc = open_document("a.md", b"Modbus TCP")
    known = Table([["Address", "Name", "Unit"], ["0x01", "Voltage", "V"], ["0x02", "Current", "A"]])
    doc.pages = [Page(None, "Modbus TCP", [known, ODD])]
    rules.read(doc, lambda t: asked.append(t))
    assert asked == [ODD]


def test_service_answers_and_refuses():
    client = create_app(Engine(load_config()), 1).test_client()
    assert client.get("/healthz").json["assistant"] is False
    send = lambda name, data, q="": client.post(f"/v1/analyze{q}", data={"document": (io.BytesIO(data), name)})
    assert send("a.txt", b"Controlled over MQTT.").json["protocols"][0]["name"] == "mqtt"
    assert (send("a.pdf", b"%PDF-1.7 x").status_code, send("a.pdf", b"%PDF-1.7 x").json["code"]) == (422, "damaged")
    assert client.post("/v1/analyze").status_code == 400
    assert send("a.txt", b"x", "?reader=columns").status_code == 403
    assert send("a.txt", b"x" * 2_000_000).status_code == 413
    assert json.dumps(send("a.txt", b"Controlled over MQTT.").json)
