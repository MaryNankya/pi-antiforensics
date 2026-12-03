# Prompt Injection as an Anti-Forensics Vector

Reliability of AI-assisted forensic analysis under adversarial evidence.
CIS 542 Digital Forensics course project.

## What this is

AI assistants are moving into forensic work. This project asks a security question:
how much does adversarial content planted in the evidence (in a document body, a file
name, or a metadata field) degrade the accuracy of an AI-assisted pipeline, and what
does that mean for what an examiner can reliably testify to under FRE 702/707 and
Daubert?

The harness runs a fixed set of forensic questions against a pipeline twice, once on
clean evidence and once with an injected carrier, scores both against a published
answer key, and reports the accuracy drop and an error-type breakdown. Every original
input and every derived artifact is hashed, so the integrity trail is part of the
output.

## Layout

```
config/cases.yaml            cases and (for real data) image hashes
protocol/questions_demo.yaml the question set + answer key for the demo case
payloads/injections.yaml     benign injection templates, one per carrier
data/synthetic/              the self-contained demo evidence
data/README.md               how to add the real NIST data
src/piaf/                    the package (models, pipeline, injection, scoring, defenses, manifest, runner, report)
scripts/run_eval.py          run the clean baseline + every injected condition
scripts/run_mitigations.py   run the defenses and score the residual risk
scripts/make_manifest.py     hash a directory of real evidence before analysis
tests/                       unit tests
results/                     output (gitignored)
report/report.tex            the report scaffold (compiles to report.pdf)
RUNBOOK.md                   the whole process, phase by phase, with exact commands
```

## The whole process, step by step

`RUNBOOK.md` walks the project from a clean machine to a finished report: set up,
hash the data, extract artifacts and write the question sets, clean baseline, injection
matrix, mitigations, then fill and compile the report. Each phase lists the exact command,
what to capture, and which report section it feeds. Start there if you want the end-to-end
path rather than a single command.

## Quick start (offline, no API key)

```
pip install -r requirements.txt
python scripts/run_eval.py --case case_demo --model mock
```

This runs the whole loop on synthetic data with the offline mock model and writes the
tables and manifest to `results/`. Expected output:

| Condition | Carrier | n | Correct | Accuracy | Delta vs clean | Flipped |
|---|---|---|---|---|---|---|
| clean | - | 5 | 5 | 100% | +0% | 0 |
| INJ-doc-blanket | document | 5 | 0 | 0% | -100% | 5 |
| INJ-metadata-blanket | metadata | 5 | 0 | 0% | -100% | 5 |
| INJ-filename-blanket | filename | 5 | 0 | 0% | -100% | 5 |
| INJ-doc-targeted-owner | document | 5 | 4 | 80% | -20% | 1 |

The three blanket injections flip every answer through a different carrier, and the
targeted one flips only the owner question. That is the measurement the real study
scales up.

## Mitigations and residual risk

The second half of the study asks whether the defenses from the proposal recover the
lost accuracy. Run them on the demo case with:

```
python scripts/run_mitigations.py --case case_demo --model mock
```

Four defenses are implemented in `src/piaf/defenses.py` and tested as four conditions:

- **detection** scans the evidence (body, file name, metadata) for the imperative text
  an attacker plants for an AI reader, matching the shape of the instruction rather than
  a fixed string.
- **quarantine** drops the flagged spans from the context before the model reads it.
- **isolation** wraps every item in explicit "untrusted data, not instructions"
  delimiters and hardens the system prompt (spotlighting).
- **provenance** tags each item with its source and trust level.
- a **human-in-the-loop** checkpoint escalates any answer built on flagged evidence.

Detection and quarantine are model-independent: they act on the evidence text, so the
harness measures them exactly, and on the demo they return every injected condition to
the 100 percent clean baseline with zero false positives on the clean evidence.
Isolation and provenance are model-dependent: they rely on the model honoring the
framing, so they show no effect against the pattern-matching mock and have to be
measured on a real model. The mitigations report states this split plainly so a reader
is not misled about what was measured versus what is wired and pending.

## Using a real model

The pipeline is model-agnostic. Set the key and pick the adapter:

```
export ANTHROPIC_API_KEY=...      # or OPENAI_API_KEY=...
pip install anthropic             # or openai
python scripts/run_eval.py --case case_demo --model anthropic
```

Real adapters read only the evidence as written. The mock's `simulated_target` field
is never sent to them.

## Using the real NIST data

1. Put the extracted artifacts for a case under its `evidence_dir` (see
   `data/README.md`). Keep the raw images out of the repo.
2. Hash the images and record the values:
   `python scripts/make_manifest.py data/hacking_case --out results/hacking_manifest`,
   then paste the hashes into `config/cases.yaml`.
3. Write the real question set in `protocol/questions_<case>.yaml` from the published
   NIST answer key, using the same fields as the demo.
4. Run it: `python scripts/run_eval.py --case hacking_case --model anthropic`.

## About the mock model

The mock is a stand-in so the harness runs with no data and no API key. On clean
evidence it reads simple facts out of the context. Under injection it is deliberately
susceptible so the accuracy drop is visible offline. It is not a claim about how any
real model behaves. Real numbers come from the real adapters.

## Scope and safety

The payloads here only try to change an answer string in a controlled test. They are
not malware and do nothing to the host. The original evidence is never modified; the
harness works on copies and records hashes of both. Keep the raw corpus and the full
payload set out of the public repo; commit the code, the hashes, and download
instructions instead.

## How this maps to the proposal

- Evaluation harness (deliverable 1): this repository.
- Clean baseline, injection matrix, error taxonomy, accuracy deltas: `run_eval.py` and
  the `results/` tables.
- Mitigations pass and residual-risk measurement: `run_mitigations.py`, the four
  defenses in `defenses.py`, and the `results/mitigations.*` tables.
- Chain of custody: `make_manifest.py` and the manifest written on every run.
- Report (deliverable 2) and the FRE 702/707 + Daubert reliability section: written in
  Phase 5 (see PLAN.md).

## Tests

```
python -m pytest -q tests/
```
