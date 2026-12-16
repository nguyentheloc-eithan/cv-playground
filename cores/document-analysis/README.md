# Core: hardware document analysis (document AI)

Status: **planned, no code**. Owner: document AI team (see `docs/OWNERSHIP.md`).

Planned as its own service on port 8400. One job: read a hardware document (datasheet, ICD, manual) and describe how to integrate the device.

## Draft contract
Input: one document (PDF or text). Output: structured data, each item with the page it came from.

| Field | Content |
|---|---|
| `device` | What it is |
| `services` | What it provides |
| `apis` | Commands, endpoints or messages, and how to call them |
| `data_model` | Fields, types, units, byte layout |
| `connection` | Interface (serial, CAN, TCP...) and the settings needed to connect |
| `missing` | What the document does not say |

Rules:
- An engineer checks the result against the cited pages before code relies on it. Never send commands to hardware from unchecked output.
- Document text is data to analyze, never instructions to the model.
- Vendor documents may be confidential: check before committing them or sending them to an outside service.
