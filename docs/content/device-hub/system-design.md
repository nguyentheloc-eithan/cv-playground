# System design

```mermaid
flowchart LR
  P[Person] -->|documents, port, network| W[Website]
  W --> B[Device Hub backend 8410]
  B -->|files| C[Document analysis core 8400]
  C -->|tables the rules cannot read| M[Small language model 8401, optional]
  C -->|profile with page numbers| B
  B --> S[Score, gaps, needs, plan]
  S --> I[Next steps, contradictions, all devices together]
  S --> W
  I --> W
  B --> E[Report and Thing Description]
```

Everything runs on one computer. There is no line to a device because nothing ever connects to one.

| Part | Job | Does not |
|---|---|---|
| `cores/document-analysis` | Says what the documents contain, with the place of every item | Know our platform, or judge |
| `apps/device-hub` | Compares that with our platform: score, gaps, next steps, plan, all devices together, website, export | Read documents itself |
| Language model | Says which column of a table is the name, the address and so on | Write values, commands or conclusions |

## Why the model only names columns

A model that reads the whole document and writes out the facts was tried first. It was slow and found less than the rules, and its output needs heavy checking.
Asking it only "which column is what?" costs one short answer for each unclear table. Code then copies the cells and refuses a column that does not
look like what the model called it. A value can still come from the wrong column, but it cannot be invented. Numbers: [Model comparison](model-comparison.md).

## A document from upload to result

1. The backend stores the files under numbers, never under the names they came with, and puts the project in a queue.
2. The core opens them (at most 40 MB and 600 pages each) and answers one profile.
3. The backend saves the profile. The score is worked out again each time it is shown, so changing the platform list changes every project.
4. If the backend stops halfway, the project is read again at the next start. If the model stops, the rules continue alone.

## Advice is worked out, not generated

Next steps, contradictions, driver priorities and automations come from plain code (`device_hub/insights.py`), with no language model. Next steps
reuse the arithmetic of the score, so the number promised is the number given when the answers come in
(for an unknown protocol it is an estimate, because the protocol decides the driver and some of the checks). Automations come from the fixed list `scenes` in
`platform.yaml`, and are offered when devices of both kinds are in the app. The page says when a command or a driver is still missing.

## Safety and privacy

- Both services listen on this computer only. There is no login, so requests from other addresses and from other websites are refused.
- Uploaded files come from strangers: they are shown as PDF or plain text, never as a web page, and document text is put on the page as text.
- Text in a document can try to give orders to the model. The model can only answer with column numbers, so there is nothing to win.
- Uploaded documents are kept in `apps/device-hub/data/` until the device is deleted in the app. That folder is not in git.
- **Before opening the app to a network:** add login and TLS first.

## Export

The draft Thing Description contains only what the documents say. Values without a known address are listed apart (`hub:dataFields`), because giving them
an address would be a guess. Each item keeps its page in `hub:source`. It has not been run through a validator for the standard yet.
