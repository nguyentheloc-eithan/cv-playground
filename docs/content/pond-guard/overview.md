# Pond Guard

Pond Guard is a research project: can one ordinary IP camera and one small computer call for help fast enough when something goes wrong at a garden pond?

**Status:** first version of the app and backend runs on a demo video ([how to run it](../../../apps/pond-guard/README.md)). Videos can be uploaded on its website and are judged exactly like the camera. No camera is installed, and the only results so far are for [falls on a public indoor dataset](training-and-evaluation.md#results-so-far). Every threshold and target in these pages is a proposal to be tested.

## What it detects

| Event | Examples | Response |
|---|---|---|
| Person falls | Slips on the bank and stays down | Urgent |
| Person enters the water | Falls in, or walks in outside maintenance mode | Urgent, sent at once |
| Animal enters the water | Cat, dog, bird | Normal alert. Urgent if the class is uncertain |
| Object enters the water | Ball, bottle, branch | Large and unidentified: urgent. Small: normal alert. Leaf: ignored |
| Fish leaves the pond | Jumps out, even if it is still on the rim | Normal alert, repeated quickly |

A fish that jumps and lands back in the water does not raise an alert.

## Safety position

> Pond Guard is a second layer of protection. It does not prevent an accident; it shortens the time until someone arrives. It never replaces a fence, a pond cover or an adult watching a child.

A fence or cover comes first. A Cochrane review concluded that adequate pool fencing can prevent about three quarters of child drownings in pools ([Cochrane](https://www.cochrane.org/evidence/CD001047_fencing-which-completely-encloses-all-sides-swimming-pool-and-isolates-it-home-effective-preventing)). That evidence is observational, old, and about pools rather than ponds, but it points the same way.

## Why it matters

- About 300,000 people drowned worldwide in 2021. Viet Nam recorded 4,019 drowning deaths that year, 40% of them children under 14 ([WHO Viet Nam, 2025](https://www.who.int/vietnam/news/detail/25-07-2025-drowning-rates-not-reducing-fast-enough--says-the-moh--who-and-partners-on-world-drowning-prevention-day)).
- Falls caused about 842,000 deaths worldwide in 2023 ([WHO](https://www.who.int/news-room/fact-sheets/detail/falls)).

## Scope

**In scope:** one fixed camera, one pond, day and night, processing inside the home network, alerts to a short list of people.

**Out of scope:** face recognition, judging whether a swimmer is in distress, fish health diagnosis, automatic calls to emergency services, and use as a certified safety device.

## Success targets

| Measure on the locked test set | People | Fish, animals, objects |
|---|---|---|
| Events detected | at least 95% | at least 80% |
| Time to alert sent, 95th percentile | 5 s | 10 s |
| False alarms | under 1 per week | under 3 per day |

How these are proven is in [Training and evaluation](training-and-evaluation.md).

## Read next

1. [Research review](research.md): what is known, what is missing, and our questions
2. [Concepts](concepts.md): the knowledge needed, in learning order
3. [System design](system-design.md): architecture, event rules and alerts
4. [Data protocol](data-protocol.md): recording, labels, splits, safety and licences
5. [Training and evaluation](training-and-evaluation.md): experiments and proof
6. [Roadmap](roadmap.md): phases, gates, risks and open decisions
