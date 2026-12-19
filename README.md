# Support Ticket Matcher

Recover a previously verified fix from an incident description while keeping products, open cases and conflicting resolutions separate. A search for “my printer is disconnected” retrieves the PrintDesk offline-printer ticket; the same ticket code supplied for DriveBox yields an abstention.

| Design decision | Why it matters |
|---|---|
| Scope to a product before ranking | Reused error codes cannot borrow another product’s fix. |
| Combine BM25 with a controlled symptom vocabulary | Exact codes and paraphrases can reach the same ticket. |
| Return the stored resolution and ticket ID | A reviewer can inspect the actual evidence behind the advice. |

**Evaluation.** The 50-question labeled suite and its 2,017-ticket scale replay pass. A six-case language diagnostic passes four cases, including both mixed-language examples. Both typo cases still abstain. The 24 repaired challenge cases are regression data; the independent 55+ case evaluation and human review are pending.

[QA checklist](QA.md) · [case-by-case results](qa/gold-cases.json) · [language diagnostic](qa/language.json) · [mutation tests](mutations.py).

Find a verified resolution for an incoming incident. Select the product and describe the symptoms or paste its error code. Every matched answer quotes a single resolved, verified ticket. A ranked candidate alone does not authorize a fix.

## Run

From the extracted directory, with Python 3.12 or 3.13:

```bash
python3 matcher.py build data/tickets.json --db support.sqlite
python3 matcher.py ask "My printer is disconnected" --product PrintDesk --db support.sqlite
python3 matcher.py ask "PR-104" --product DriveBox --db support.sqlite
```

The first question cites T001 and gives its printer reconnection instructions. The second abstains because that code belongs to a different product. Products in the example corpus are PrintDesk, DriveBox, MeetRoom, DeskBI and Pulse. The data contains 17 verified cases and two excluded controls. All are fictional. Code and fixtures run offline, with no installation or model downloads.

## Pipeline

The importer validates UTF-8 JSON, record fields, IDs, size and sensitive-content patterns. An atomic SQLite transaction persists only resolved, verified cases. The matcher compares source and index digests at query time. Changes require a rebuild. Each product is searched separately; exact error codes constrain candidates. BM25 matches lexical terms while cosine similarity over a curated English symptom vocabulary matches paraphrases. For example, “disconnected” and “unreachable” represent the same offline symptom. Scores are inspectable. The generator returns a verbatim resolution or abstains when support is insufficient or competing fixes conflict. `--top-k` controls the number of candidates shown.

To import other tickets, follow the schema of data/tickets.json. Error code may be empty. Each record is an atomic case with one resolution. The corpus file limit is 512 KiB and each text field is limited to 8,000 characters. Use trusted, de-identified data; pattern screening does not anonymize arbitrary text. The matching vocabulary and informational-intent filter are finite. Handling new products, multilingual symptoms, unsupported qualifiers and multi-incident requests requires further evaluation.

## Repeat the measurements

```bash
python3 -m unittest discover -s tests -v
python3 coverage_run.py
python3 mutations.py
python3 evaluate.py
```

Tests use unittest and can also be collected by pytest. The evaluator checks the frozen build and predeclared thresholds, runs the real CLI, compares quality against qa/baseline.json, and records timings and per-case decisions. First-freeze results preserve failures from before repair. The 24 challenge questions are regression data after tuning. See QA.md and HUMAN-REVIEW.md for release status.

## Shared Hindi–English glossary

Both Support Ticket Matcher and Research Claim Finder use the same small, inspectable [phrase glossary](data/glossary.json) and [translation module](rag_language.py). The CLI ships with a local copy so each project runs offline. The glossary preserves unfamiliar terms and translates explicit negation. It covers selected phrases and does not provide general Hindi translation.

---

## Architecture & Repository Map

```mermaid
flowchart TD
    root["support-ticket-matcher"]
    root --> n0["qa/ (24 files): Project file"]
    root --> n1["data/ (2 files): Datasets"]
    root --> n2["tests/ (2 files): Automated tests"]
    root --> n3["coverage_run.py: Python source module"]
    root --> n4["evaluate.py: Python source module"]
    root --> n5["HUMAN-REVIEW.md: Documentation"]
```
