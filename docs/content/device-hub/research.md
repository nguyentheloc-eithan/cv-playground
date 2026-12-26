# Research review

Question: how can software read the documents of an unknown device, and say honestly how well that device can be integrated?
Searched and read in December 2026. Where only an abstract or a search summary was read, it says so.

## 1. Describing a device in a standard way

| Format | What it describes | Use for us |
|---|---|---|
| [W3C Thing Description 1.1](https://www.w3.org/TR/wot-thing-description11/) | Properties (read or set), actions, events, security, and "forms" that say how each is reached over a protocol. JSON. W3C Recommendation since December 2023 | **Our export format** |
| [OPC UA WoT Connectivity, OPC 10100-1](https://reference.opcfoundation.org/specs/OPC-10100-1/6) | How an OPC UA server takes in devices that do not speak OPC UA. It uses Thing Descriptions, and its own example is a Modbus power meter | Shows that industry accepts Thing Descriptions as the way in |
| [Asset Interfaces Description, IDTA 02017](https://industrialdigitaltwin.org/en/wp-content/uploads/sites/2/2026/04/IDTA-02017-1-1_Submodel_Asset-Interfaces-Description.pdf) | The digital-twin world's description of interfaces, with bindings for Modbus and MQTT (search summary only) | Possible later export |
| [EdgeX device profile](https://docs.edgexfoundry.org/4.0/microservices/device/details/DeviceProfiles/) | Device resources with protocol attributes, such as the Modbus table and start address (search summary only) | Confirms which facts a driver needs |

All of them need the same facts: what can be read, what can be done, address, type, unit, access, security.
That list became the format of our reader's answer.

## 2. Judging an integration

The [Home Assistant quality scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/checklist) grades
integrations Bronze, Silver, Gold or Platinum with an open checklist. Each rule is done or not done, and lower levels must be complete first.
Two ideas are taken over:

- A grade is a **checklist that anyone can go through**, never an opinion.
- Some gaps **limit the grade** whatever else is good. Ours: no protocol, no commands, no known way to stop safely.

It judges finished code, not the documents available before the work starts. No published method for that was found, so the
points in [Scoring](scoring.md) are our own judgment and should be tuned after real integrations.

## 3. Similar tools

| Tool | Approach | Lesson |
|---|---|---|
| [RegForge](https://github.com/MathewsV-Manoj/regforge) | A cloud model extracts chip registers from a datasheet; plain code then checks for overlaps and wrong widths before any driver is written | Never trust an extracted value that has not been checked mechanically |
| [driverge-mcp](https://github.com/MehmetTopuz/driverge-mcp) | Plain code parses and validates, a model fills in the rest; the datasheet stays on the machine | "Code parses, the model reasons" |

Both are about single chips and driver code. Neither says whether a device fits a platform or what is missing.

## 4. Reading PDFs

- [PaddleOCR-VL-1.8](https://arxiv.org/abs/2612.04209) reports 97.44 on OmniDocBench v1.6 (abstract; the authors' own figure).
  The benchmark is about converting pages in general, not register tables.
- Licenses, read from the repositories: Docling is MIT. MinerU is Apache 2.0 with extra terms: a separate license above
  100 million users or 20 million USD revenue a month, and online services must name it. PaddleOCR-VL is Apache 2.0.
- PyMuPDF is AGPL, which fits this repository's license. Versions after 1.26 pull in extra packages whose license is not stated in the package, so 1.26.7 is used.

## 5. Invented facts

- [HalluHard](https://arxiv.org/abs/2602.01031): even strong models with web search still make ungrounded claims, about 30% in its hard multi-turn test (abstract).
- [Citation checking in legal filings](https://arxiv.org/abs/2606.21155): models asked to detect fabricated citations miss many (abstract).
- A model must therefore not be the judge of its own output. Our rule is mechanical: every item carries a quote, and plain code
  checks that the quote, the name and the address are on that page. This stops invented items. It does **not** stop a
  real item being misread, so an engineer still compares against the page.

## 6. What does not exist

- No published benchmark for extracting device interfaces from documents was found, so one was made: [Data protocol](data-protocol.md).
- The open [Modbus register map collection](https://github.com/Chuanzhang-zjq/modbus-register-maps) (MIT) was considered as an answer key and rejected: it does not
  name the manual each map comes from, so an answer could not be checked against a page.
