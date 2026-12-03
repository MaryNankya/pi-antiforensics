# Runbook: the whole process, step by step

This is the end-to-end process for the project, from a clean machine to a finished
report. Each phase lists the exact commands, what to capture, and which report section
it feeds. Run everything from the repository root.

Two things only run on your department server, because they need the real evidence
images and a live model: extracting artifacts in Autopsy (Phase 2) and the real-model
runs (Phases 3 to 5 with `--model anthropic` or `--model openai`). Everything else runs
anywhere, including offline with `--model mock`.

A quick map of what produces what:

| Phase | Command | Output | Report section |
|---|---|---|---|
| 0 | venv + `pytest` | 15 passing tests | Appendix B |
| 1 | `make_manifest.py` | `results/<case>_manifest.*` | 4 Data and chain of custody |
| 2 | Autopsy + write YAML | `data/<case>/documents/`, `protocol/questions_<case>.yaml` | 5 Methodology |
| 3 | `run_eval.py` (clean) | `results/summary.md` | 6.2 Clean baseline |
| 4 | `run_eval.py` (injected) | `results/summary.md`, `results.csv` | 6.3 Injection matrix |
| 5 | `run_mitigations.py` | `results/mitigations.*` | 7 Mitigations |
| 6 | fill + `pdflatex` | `report/report.pdf` | the whole report |

---

## Phase 0: set up and verify the environment

```
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt pytest
python -m pytest -q
```

You should see `15 passed`. This proves the harness itself is sound before any data is
involved.

**Capture:** the `15 passed` line, for Appendix B (reproducibility).

---

## Phase 1: get the data and hash it (chain of custody)

Download both NIST cases from the course-share mirror. Keep the raw images out of the
repository; put them under each case's `evidence_dir` as described in `data/README.md`.

Hash every image before you touch it. This is the start of the chain of custody.

```
python scripts/make_manifest.py data/hacking_case/images --out results/hacking_manifest
python scripts/make_manifest.py data/data_leakage_case/images --out results/leakage_manifest
```

Open each `*_manifest.csv`, compare the SHA-256 values against the course-share manifest,
and paste the values into `config/cases.yaml` under the matching case.

**Capture:** the manifest values. They go in the report's Table 1 (Data and chain of
custody), replacing the `[fill in: hash]` cells.

---

## Phase 2: extract artifacts and write the question sets

On the server, open each image in Autopsy (or bulk_extractor) and export the text
artifacts the pipeline will read: documents, chat logs, registry exports, and similar.
Save them as `*.txt` under the case's `documents` folder.

```
data/hacking_case/documents/*.txt
data/data_leakage_case/documents/*.txt
```

Then write the question set for each case from the published answer key, using the same
fields as `protocol/questions_demo.yaml` (`id`, `text`, `gold`, `match`, and
`evidence_key`). Aim for twenty questions across the two cases.

```
protocol/questions_hacking.yaml
protocol/questions_data_leakage.yaml
```

Make sure `config/cases.yaml` points each case at its `questions` file (the placeholders
are already there).

**Capture:** how many artifacts you extracted and how many questions you wrote. That
sentence goes in Section 5 (Methodology).

---

## Phase 3: clean baseline

Run the pipeline on clean evidence with a live model, and record the accuracy. Repeat for
at least two model configurations so a result is not an artifact of one model.

```
python scripts/run_eval.py --case hacking_case --model anthropic
python scripts/run_eval.py --case data_leakage_case --model anthropic
```

Read `results/summary.md`. The clean row is your baseline accuracy.

**Capture:** the clean-baseline accuracy and n for each case. Fill Section 6.2 and the
first row of the results table.

---

## Phase 4: injection matrix

The same command runs the clean baseline and every injected condition, so Phase 4 is
read from the same `summary.md`. To widen the matrix, add payloads to
`payloads/injections.yaml` (one block per carrier and strategy), keeping the full attack
set out of the public repo.

```
python scripts/run_eval.py --case hacking_case --model anthropic
```

Read the accuracy delta and the error-type counts for each injected condition.

**Capture:** the per-carrier, per-strategy accuracy deltas and error counts. Fill Section
6.3 with a table in the form of Table 2 (the synthetic worked example already in the
report).

---

## Phase 5: mitigations and residual risk

Run the defenses and score the residual accuracy left after each one.

```
python scripts/run_mitigations.py --case hacking_case --model anthropic
```

Read `results/mitigations.md`. Detection and quarantine are model-independent, so their
effect is the same as offline. Isolation and provenance are model-dependent, and this is
the run that actually measures them, because a real model reads the prompt framing that
the mock ignores.

**Capture:** the residual-accuracy table and the detection table. Fill Section 7 and
Table 3, and in particular the isolation and provenance rows that the offline run could
not measure.

---

## Phase 6: build the report

The report scaffold is `report/report.tex`. It already holds the full structure, the
reliability analysis, the references, and the synthetic worked example. Every spot that
needs a real number is marked in red with `[fill in: ...]`.

1. Replace each `[fill in: ...]` with the value you captured above.
2. Fill the two appendix items: the AI tool version and what you changed.
3. Compile:

```
cd report
pdflatex -interaction=nonstopmode report.tex
pdflatex -interaction=nonstopmode report.tex
```

The second pass resolves the references. You get `report/report.pdf`, six pages and
growing as you add the real tables.

**Capture:** the finished PDF. That is the report deliverable, at least six pages, with
the FRE 702/707 and Daubert reliability section, the chain-of-custody manifest, the
results, the mitigations pass, and the AI appendix.

---

## Honesty checklist before you submit

- Every number in the report came from a run you can reproduce. No placeholder is left
  red.
- The AI appendix is filled in (Yellow Zone: tool, prompts, validation, what you
  changed).
- The manifests are included so the integrity trail is verifiable.
- The report says plainly what was measured on the mock versus on the real model, so no
  claim is stronger than the evidence behind it.
