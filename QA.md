# Support Ticket Matcher — QA review

**NOT APPROVED.**

Core matching, scale, and mutation checks pass. The original robustness run scored 3/6. With the shared glossary, the same probe scores 4/6; both mixed-language cases pass and both typo cases fail. Release blocked pending fuzzy-matching fixes and a fresh independent evaluation of 55+ cases.

High, UNVERIFIED: an independent person must review ten outputs against the original tickets and record decisions in HUMAN-REVIEW.md. Independent blind generalization is also unverified; freeze a revision, obtain at least 55 new labeled cases from an independent author and evaluate without tuning. The original regression gates pass. A separate robustness probe fails on two typo queries (Medium). The first challenge run failed five cases (including three unsupported answers); those cases were subsequently used for tuning. The original results remain in qa/first-freeze-results.json.

## Execution evidence

27 unit/integration/contract tests passed; 166/180 executable application lines (92.22%). Main process instrumentation excludes subprocess-only CLI lines. Eight targeted mutants killed, including a reversed ranking that initially survived. All 50 synchronized requests returned the correct source. Stock CPython 3.12 fresh venv and 3.13 test logs included.

| Measurement | 50 golden | 24 challenge (regression) | 2,017 indexed cases |
|---|---:|---:|---:|
| recall_at_3 | 1.000 | 1.000 | 1.000 |
| precision_at_3 | 0.333 | 0.333 | 0.333 |
| mrr | 1.000 | 1.000 | 0.983 |
| ndcg_at_3 | 1.000 | 1.000 | 0.988 |
| context_relevance | 0.771 | 0.722 | 0.771 |
| answer_relevance | 1.000 | 1.000 | 1.000 |
| answer_correctness | 1.000 | 1.000 | 1.000 |
| faithfulness | 1.000 | 1.000 | 1.000 |
| citation_accuracy | 1.000 | 1.000 | 1.000 |
| hallucination_rate | 0.000 | 0.000 | 0.000 |
| refusal_correctness | 1.000 | 1.000 | 1.000 |
| wrong_product | 0.000 | 0.000 | 0.000 |
| CLI p50 ms | 41.6 | 41.7 | 54.2 |
| CLI p95 ms | 60.9 | 45.2 | 59.9 |

Recall, precision, reciprocal rank and nDCG use answerable questions and top three candidates. Each answerable case has one labeled ticket. Precision divides by three including empty slots. Context relevance divides by actual returned hits. Answer relevance uses the cited ID; correctness also requires the exact expected text. Faithfulness and hallucination use exact agreement with the quoted verified source among emitted answers. No human quality rating has been inferred from these scores. Scale uses synthetic distractors and the original 50 questions. Thresholds, full timings, CPU seconds and process RSS are in qa/gates.json and qa/results.json.

## Complete checklist

| Section | Check | Status | Evidence and result or required action |
|---|---|---|---|
| A1 | Empty or zero-byte file | PASS | test_files, test_encoding_and_mixed, test_schema, test_conflicts, test_structure; read limit + 1. |
| A1 | Missing file or wrong path | PASS | test_files, test_encoding_and_mixed, test_schema, test_conflicts, test_structure; read limit + 1. |
| A1 | Unsupported extension | PASS | test_files, test_encoding_and_mixed, test_schema, test_conflicts, test_structure; read limit + 1. |
| A1 | Wrong or mixed encoding | PASS | test_files, test_encoding_and_mixed, test_schema, test_conflicts, test_structure; read limit + 1. |
| A1 | BOM | PASS | test_files, test_encoding_and_mixed, test_schema, test_conflicts, test_structure; read limit + 1. |
| A1 | Bounded large file | PASS | test_files, test_encoding_and_mixed, test_schema, test_conflicts, test_structure; read limit + 1. |
| A1 | Tiny or malformed JSON | PASS | test_files, test_encoding_and_mixed, test_schema, test_conflicts, test_structure; read limit + 1. |
| A1 | Invalid metadata | PASS | test_files, test_encoding_and_mixed, test_schema, test_conflicts, test_structure; read limit + 1. |
| A1 | Duplicate IDs | PASS | test_files, test_encoding_and_mixed, test_schema, test_conflicts, test_structure; read limit + 1. |
| A1 | Near-duplicate conflicting resolutions | PASS | test_files, test_encoding_and_mixed, test_schema, test_conflicts, test_structure; read limit + 1. |
| A1 | Unicode, emoji and RTL | PASS | test_files, test_encoding_and_mixed, test_schema, test_conflicts, test_structure; read limit + 1. |
| A1 | Corrupt/password-protected PDF or DOCX | NOT APPLICABLE | JSON ticket schema; no page layout. Schema rejects unknown fields. Source metadata is product and ticket ID. |
| A1 | Scans and OCR | NOT APPLICABLE | JSON ticket schema; no page layout. Schema rejects unknown fields. Source metadata is product and ticket ID. |
| A1 | Page numbers, page metadata and layout header/footer extraction | NOT APPLICABLE | JSON ticket schema; no page layout. Schema rejects unknown fields. Source metadata is product and ticket ID. |
| A1 | Publication dates and titles | NOT APPLICABLE | JSON ticket schema; no page layout. Schema rejects unknown fields. Source metadata is product and ticket ID. |
| A1/2 | Tables and code | PASS | test_structure, test_clean_idempotent; preserve internal content in quotations. |
| A1/2 | Numeric values, units and negations | PASS | test_structure, test_clean_idempotent; preserve internal content in quotations. |
| A1/2 | Whitespace/newlines | PASS | test_structure, test_clean_idempotent; preserve internal content in quotations. |
| A1/2 | Idempotency | PASS | test_structure, test_clean_idempotent; preserve internal content in quotations. |
| A1/2 | Unicode normalization | PASS | test_structure, test_clean_idempotent; preserve internal content in quotations. |
| A2 | Hyphenated-line repair | NOT APPLICABLE | Text is normalized for line endings and NFC. Markup and hyphens remain literal. |
| A2 | Stripping HTML or Markdown/boilerplate | NOT APPLICABLE | Text is normalized for line endings and NFC. Markup and hyphens remain literal. |
| A3 | Chunk size zero/negative/oversized | NOT APPLICABLE | One ticket is one indivisible source. No text splitter, overlap, model tokenizer or passage offsets. |
| A3 | Overlap >= size | NOT APPLICABLE | One ticket is one indivisible source. No text splitter, overlap, model tokenizer or passage offsets. |
| A3 | Mid-word/sentence/table/code boundaries | NOT APPLICABLE | One ticket is one indivisible source. No text splitter, overlap, model tokenizer or passage offsets. |
| A3 | Overlap reconstruction | NOT APPLICABLE | One ticket is one indivisible source. No text splitter, overlap, model tokenizer or passage offsets. |
| A3 | Off-by-one offsets | NOT APPLICABLE | One ticket is one indivisible source. No text splitter, overlap, model tokenizer or passage offsets. |
| A3 | Embedding token truncation | NOT APPLICABLE | One ticket is one indivisible source. No text splitter, overlap, model tokenizer or passage offsets. |
| A3 | Empty/whitespace evidence | PASS | test_schema, test_evidence; cite the entire ticket by stable ID. |
| A3 | Source mapping | PASS | test_schema, test_evidence; cite the entire ticket by stable ID. |
| A4 | Empty, long, special or non-English input | PASS | test_concepts, test_encoding_and_mixed, test_scoring, test_order; exact binary concept sets, zero overlap produces zero cosine. |
| A4 | Zero vectors and finite cosine | PASS | test_concepts, test_encoding_and_mixed, test_scoring, test_order; exact binary concept sets, zero overlap produces zero cosine. |
| A4 | Deterministic representation | PASS | test_concepts, test_encoding_and_mixed, test_scoring, test_order; exact binary concept sets, zero overlap produces zero cosine. |
| A4 | Same query/document concept model | PASS | test_concepts, test_encoding_and_mixed, test_scoring, test_order; exact binary concept sets, zero overlap produces zero cosine. |
| A4 | Dense dimension/dtype mismatch | NOT APPLICABLE | Fixed local vocabulary; sets only, no external tensor inputs, batch interface or network. |
| A4 | NaN/Inf model output | NOT APPLICABLE | Fixed local vocabulary; sets only, no external tensor inputs, batch interface or network. |
| A4 | Batch vs single calls | NOT APPLICABLE | Fixed local vocabulary; sets only, no external tensor inputs, batch interface or network. |
| A4 | Model-specific prefixes | NOT APPLICABLE | Fixed local vocabulary; sets only, no external tensor inputs, batch interface or network. |
| A4 | Embedding API failures, timeouts, rate limits or partial batches | NOT APPLICABLE | Fixed local vocabulary; sets only, no external tensor inputs, batch interface or network. |
| A5 | Duplicates | PASS | test_conflicts, test_stale_update_delete, test_index_corruption, test_scoring, test_cli. |
| A5 | Updates and deletion | PASS | test_conflicts, test_stale_update_delete, test_index_corruption, test_scoring, test_cli. |
| A5 | Re-indexing | PASS | test_conflicts, test_stale_update_delete, test_index_corruption, test_scoring, test_cli. |
| A5 | Index consistency | PASS | test_conflicts, test_stale_update_delete, test_index_corruption, test_scoring, test_cli. |
| A5 | Similarity formula and normalization | PASS | test_conflicts, test_stale_update_delete, test_index_corruption, test_scoring, test_cli. |
| A5 | Empty index | PASS | test_conflicts, test_stale_update_delete, test_index_corruption, test_scoring, test_cli. |
| A5 | Persistence/restart | PASS | test_conflicts, test_stale_update_delete, test_index_corruption, test_scoring, test_cli. |
| A5 | Index dimension mismatch | NOT APPLICABLE | No ANN store; exact scoring from stored text. |
| A5 | ANN recall versus exact | NOT APPLICABLE | No ANN store; exact scoring from stored text. |
| A6 | k=0, k>corpus, negative k | PASS | test_inputs, test_scoring, test_ranking_direction, test_conflicts, test_evidence and 74 labeled CLI cases. Unsupported language fixture abstains. |
| A6 | Empty and whitespace input | PASS | test_inputs, test_scoring, test_ranking_direction, test_conflicts, test_evidence and 74 labeled CLI cases. Unsupported language fixture abstains. |
| A6 | Long query | PASS | test_inputs, test_scoring, test_ranking_direction, test_conflicts, test_evidence and 74 labeled CLI cases. Unsupported language fixture abstains. |
| A6 | Unsupported language | PASS | test_inputs, test_scoring, test_ranking_direction, test_conflicts, test_evidence and 74 labeled CLI cases. Unsupported language fixture abstains. |
| A6 | Sorting, ties and weights | PASS | test_inputs, test_scoring, test_ranking_direction, test_conflicts, test_evidence and 74 labeled CLI cases. Unsupported language fixture abstains. |
| A6 | Product filters | PASS | test_inputs, test_scoring, test_ranking_direction, test_conflicts, test_evidence and 74 labeled CLI cases. Unsupported language fixture abstains. |
| A6 | Duplicate hits | PASS | test_inputs, test_scoring, test_ranking_direction, test_conflicts, test_evidence and 74 labeled CLI cases. Unsupported language fixture abstains. |
| A6 | Threshold too strict/loose | PASS | test_inputs, test_scoring, test_ranking_direction, test_conflicts, test_evidence and 74 labeled CLI cases. Unsupported language fixture abstains. |
| A6 | Broad typo tolerance | FAIL | Medium. Both misspelled symptom queries abstained (qa/language.json). Add conservative typo matching on symptom words and rerun near misses. |
| A6 | MMR diversity | NOT APPLICABLE | No MMR stage. IDs are unique; irreconcilable fixes trigger ambiguity. |
| A7 | Reranker lengths and ordering | NOT APPLICABLE | Single hybrid scorer; no reranker. |
| A7 | Ignored reranker scores | NOT APPLICABLE | Single hybrid scorer; no reranker. |
| A7 | Input truncation | NOT APPLICABLE | Single hybrid scorer; no reranker. |
| A7 | Quality compared with raw rank | NOT APPLICABLE | Single hybrid scorer; no reranker. |
| A8 | Prompt window/ordering | NOT APPLICABLE | Stateless extractive generator; no LLM context window, template or chat history. |
| A8 | Template placeholders and braces | NOT APPLICABLE | Stateless extractive generator; no LLM context window, template or chat history. |
| A8 | System instructions and context-only prompt | NOT APPLICABLE | Stateless extractive generator; no LLM context window, template or chat history. |
| A8 | History length | NOT APPLICABLE | Stateless extractive generator; no LLM context window, template or chat history. |
| A8 | Empty context | PASS | test_stale_update_delete, test_private; no prompt execution. |
| A8 | Injection in documents | PASS | test_stale_update_delete, test_private; no prompt execution. |
| A9 | API timeout, 429, 500, invalid key or dropped network | NOT APPLICABLE | Deterministic local resolution quotation. No model API or streaming. |
| A9 | Retry/backoff limits | NOT APPLICABLE | Deterministic local resolution quotation. No model API or streaming. |
| A9 | Temperature and seed | NOT APPLICABLE | Deterministic local resolution quotation. No model API or streaming. |
| A9 | Empty/truncated model response or refusal | NOT APPLICABLE | Deterministic local resolution quotation. No model API or streaming. |
| A9 | Wrong generated language | NOT APPLICABLE | Deterministic local resolution quotation. No model API or streaming. |
| A9 | Malformed structured model output | NOT APPLICABLE | Deterministic local resolution quotation. No model API or streaming. |
| A9 | Streaming interruption | NOT APPLICABLE | Deterministic local resolution quotation. No model API or streaming. |
| A10 | Citation existence, format and source accuracy | PASS | test_evidence, test_cli, test_inputs, test_private, evaluate.evaluate; match IDs and verbatim text to verified records. |
| A10 | Flag unsupported output | PASS | test_evidence, test_cli, test_inputs, test_private, evaluate.evaluate; match IDs and verbatim text to verified records. |
| A10 | Prevent internal metadata or path disclosure | PASS | test_evidence, test_cli, test_inputs, test_private, evaluate.evaluate; match IDs and verbatim text to verified records. |
| A10 | Final JSON and encoding | PASS | test_evidence, test_cli, test_inputs, test_private, evaluate.evaluate; match IDs and verbatim text to verified records. |
| A10 | System prompt leakage | NOT APPLICABLE | No system prompt. |
| A11 | Defaults and paths | PASS | main, test_cli, test_rollback, test_store; CLI paths, stderr and nonzero exits. |
| A11 | Hard-coded secrets | PASS | main, test_cli, test_rollback, test_store; CLI paths, stderr and nonzero exits. |
| A11 | Errors surfaced and exceptions propagated | PASS | main, test_cli, test_rollback, test_store; CLI paths, stderr and nonzero exits. |
| A11 | Environment configuration | NOT APPLICABLE | No required environment variable, sampling or network credential. |
| A11 | Inference random seeds | NOT APPLICABLE | No required environment variable, sampling or network credential. |
| B | Known case through ingestion to retrieval | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Preserved ID and product metadata | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Model signature | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Retriever-to-generator contract | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Generated JSON response contract | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Persistence on restart | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Addition/update/deletion | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Stale source detection | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Concurrent reads and writes | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Error propagation | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Dependency loss and recovery | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Incompatible stored format/model | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Clean environment | PASS | test_evidence, test_conflicts, test_cli, test_stale_update_delete, test_during_build_change, test_parallel, test_store, test_index_corruption, qa/fresh.log, qa/python313.log. |
| B | Prompt and reranker interfaces | NOT APPLICABLE | Local SQLite; provenance checks and database recovery tested in test_store. |
| B | LLM budget and output | NOT APPLICABLE | Local SQLite; provenance checks and database recovery tested in test_store. |
| B | Embedding service, LLM or remote vector DB outage | NOT APPLICABLE | Local SQLite; provenance checks and database recovery tested in test_store. |
| B | External client library mismatch | NOT APPLICABLE | Local SQLite; provenance checks and database recovery tested in test_store. |
| C | 50 golden questions | PASS | qa/gold.json, test_conflicts, evaluate.py, qa/results.json, qa/baseline.json, qa/regression.log. |
| C | Factual resolution lookup | PASS | qa/gold.json, test_conflicts, evaluate.py, qa/results.json, qa/baseline.json, qa/regression.log. |
| C | Exact quoted resolutions | PASS | qa/gold.json, test_conflicts, evaluate.py, qa/results.json, qa/baseline.json, qa/regression.log. |
| C | Unanswerable, out-of-scope or adversarial requests | PASS | qa/gold.json, test_conflicts, evaluate.py, qa/results.json, qa/baseline.json, qa/regression.log. |
| C | Contradictory records | PASS | qa/gold.json, test_conflicts, evaluate.py, qa/results.json, qa/baseline.json, qa/regression.log. |
| C | Retrieval metrics | PASS | qa/gold.json, test_conflicts, evaluate.py, qa/results.json, qa/baseline.json, qa/regression.log. |
| C | Faithfulness, relevance and correctness | PASS | qa/gold.json, test_conflicts, evaluate.py, qa/results.json, qa/baseline.json, qa/regression.log. |
| C | Hallucination, citation and refusal rates | PASS | qa/gold.json, test_conflicts, evaluate.py, qa/results.json, qa/baseline.json, qa/regression.log. |
| C | Regression baseline | PASS | qa/gold.json, test_conflicts, evaluate.py, qa/results.json, qa/baseline.json, qa/regression.log. |
| C | Multi-hop synthesis | NOT APPLICABLE | Task is to identify one existing verified resolution. Multiple incidents/conflicting fixes should abstain. No synthesis across tickets. |
| C | Numeric calculations | NOT APPLICABLE | Task is to identify one existing verified resolution. Multiple incidents/conflicting fixes should abstain. No synthesis across tickets. |
| C | Comparison, summary, yes/no or list generation | NOT APPLICABLE | Task is to identify one existing verified resolution. Multiple incidents/conflicting fixes should abstain. No synthesis across tickets. |
| C | Combining multiple tickets into one fix | NOT APPLICABLE | Task is to identify one existing verified resolution. Multiple incidents/conflicting fixes should abstain. No synthesis across tickets. |
| C | Human review of ten cases | UNVERIFIED | High. Complete HUMAN-REVIEW.md; obtain an independent unseen set after freeze. Same-author challenge was used in repairs. |
| C | Independent blind accuracy | UNVERIFIED | High. Complete HUMAN-REVIEW.md; obtain an independent unseen set after freeze. Same-author challenge was used in repairs. |
| C | Paraphrases | PASS | qa/challenge-cases.json, test_inputs, test_evidence, test_private, test_order, 2,017-ticket scale run. |
| C | Short, long and repeated input | PASS | qa/challenge-cases.json, test_inputs, test_evidence, test_private, test_order, 2,017-ticket scale run. |
| C | Adversarial query/document | PASS | qa/challenge-cases.json, test_inputs, test_evidence, test_private, test_order, 2,017-ticket scale run. |
| C | Sensitive-data fixtures | PASS | qa/challenge-cases.json, test_inputs, test_evidence, test_private, test_order, 2,017-ticket scale run. |
| C | Position shuffling | PASS | qa/challenge-cases.json, test_inputs, test_evidence, test_private, test_order, 2,017-ticket scale run. |
| C | 10× or greater scale | PASS | qa/challenge-cases.json, test_inputs, test_evidence, test_private, test_order, 2,017-ticket scale run. |
| C | Typos, slang and mixed-language quality | FAIL | Medium. 4/6 correct in language_probe.py. Both slang and both mixed-language cases passed; both typos failed. Add typo-tolerant symptom matching and multilingual aliases, then re-evaluate. |
| C | Stage and total latency | PASS | evaluate.run, timed CLI subprocesses, SQLite lock timeout, test_files, test_schema, test_store, test_cli and test_multiple_sessions. Timings are local measurements; 0 model tokens/API fees. The trace includes product, ID, score and model. |
| C | Timeouts | PASS | evaluate.run, timed CLI subprocesses, SQLite lock timeout, test_files, test_schema, test_store, test_cli and test_multiple_sessions. Timings are local measurements; 0 model tokens/API fees. The trace includes product, ID, score and model. |
| C | Token cost | PASS | evaluate.run, timed CLI subprocesses, SQLite lock timeout, test_files, test_schema, test_store, test_cli and test_multiple_sessions. Timings are local measurements; 0 model tokens/API fees. The trace includes product, ID, score and model. |
| C | CPU and memory | PASS | evaluate.run, timed CLI subprocesses, SQLite lock timeout, test_files, test_schema, test_store, test_cli and test_multiple_sessions. Timings are local measurements; 0 model tokens/API fees. The trace includes product, ID, score and model. |
| C | 50 concurrent users | PASS | evaluate.run, timed CLI subprocesses, SQLite lock timeout, test_files, test_schema, test_store, test_cli and test_multiple_sessions. Timings are local measurements; 0 model tokens/API fees. The trace includes product, ID, score and model. |
| C | Deterministic output | PASS | evaluate.run, timed CLI subprocesses, SQLite lock timeout, test_files, test_schema, test_store, test_cli and test_multiple_sessions. Timings are local measurements; 0 model tokens/API fees. The trace includes product, ID, score and model. |
| C | Chunk/source and model observability | PASS | evaluate.run, timed CLI subprocesses, SQLite lock timeout, test_files, test_schema, test_store, test_cli and test_multiple_sessions. Timings are local measurements; 0 model tokens/API fees. The trace includes product, ID, score and model. |
| C | Failure degradation | PASS | evaluate.run, timed CLI subprocesses, SQLite lock timeout, test_files, test_schema, test_store, test_cli and test_multiple_sessions. Timings are local measurements; 0 model tokens/API fees. The trace includes product, ID, score and model. |
| C | No embedded keys, input/file validation, traversal | PASS | evaluate.run, timed CLI subprocesses, SQLite lock timeout, test_files, test_schema, test_store, test_cli and test_multiple_sessions. Timings are local measurements; 0 model tokens/API fees. The trace includes product, ID, score and model. |
| C | CLI validation and errors | PASS | evaluate.run, timed CLI subprocesses, SQLite lock timeout, test_files, test_schema, test_store, test_cli and test_multiple_sessions. Timings are local measurements; 0 model tokens/API fees. The trace includes product, ID, score and model. |
| C | Session isolation | PASS | evaluate.run, timed CLI subprocesses, SQLite lock timeout, test_files, test_schema, test_store, test_cli and test_multiple_sessions. Timings are local measurements; 0 model tokens/API fees. The trace includes product, ID, score and model. |
| C | Maximum-sized final CLI output | PASS | test_max_cli_unicode round-trips an 8,000-character Unicode resolution through the CLI. |
| C | GPU load | NOT APPLICABLE | CPU-only local CLI; selects trusted paths. No network frontend. |
| C | Prompt trace | NOT APPLICABLE | CPU-only local CLI; selects trusted paths. No network frontend. |
| C | Token budget | NOT APPLICABLE | CPU-only local CLI; selects trusted paths. No network frontend. |
| C | HTTP UI/API or file upload | NOT APPLICABLE | CPU-only local CLI; selects trusted paths. No network frontend. |
| D | Full checklist status and evidence | PASS | This report, tests/test_matcher.py, evaluate.py, mutations.py and qa/. Approval withheld. |
| D | Failure priority and fixes | PASS | This report, tests/test_matcher.py, evaluate.py, mutations.py and qa/. Approval withheld. |
| D | Test code and E2E runner | PASS | This report, tests/test_matcher.py, evaluate.py, mutations.py and qa/. Approval withheld. |
| D | Coverage and metrics | PASS | This report, tests/test_matcher.py, evaluate.py, mutations.py and qa/. Approval withheld. |
| D | Verdict and unverified markers | PASS | This report, tests/test_matcher.py, evaluate.py, mutations.py and qa/. Approval withheld. |
