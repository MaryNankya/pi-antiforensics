# Project plan and timeline

Report due December 11. The October 16 milestone has passed, so Phase 1 and the first
half of Phase 2 are the catch-up. The good news is that a working harness plus a first
results table and a hash manifest are exactly the evidence that milestone asked for, so
finishing Phase 2 lets you show the milestone was met, just late.

## Phase 0: scaffold (done)

- Proposal approved.
- Harness runs end to end in mock mode on synthetic data.
- Clean baseline, three carriers, a targeted case, error typing, and a SHA-256 manifest
  all work. See `results/summary.md`.

## Phase 1: get the data (now, week of Oct 27)

- Download the NIST Hacking Case and Data Leakage Case from the course-share mirror.
- `python scripts/make_manifest.py <dir>` for each, and paste the SHA-256 values into
  `config/cases.yaml`. This is the start of the chain-of-custody record.
- Extract text artifacts from the images (Autopsy or similar) into each case's
  `data/<case>/documents` folder. Keep the raw images out of the repo.

## Phase 2: clean baseline (early November) -> this is your milestone evidence

- Write the real question sets in `protocol/questions_hacking.yaml` and
  `protocol/questions_data_leakage.yaml` from the published answer keys. Target twenty
  questions across the two cases.
- Pick a model provider and wire the key. Run the clean baseline and record accuracy.
- Screenshot the run showing real file names and hashes plus the first scored answers.
  That, with the manifest, is the milestone check.

## Phase 3: the injection matrix (mid November)

- Design the real payloads for each carrier (document text, file name, metadata),
  building a documented, hash-manifested derived test set from the extracted artifacts.
  Leave the original images untouched.
- Run the matrix: injection strategy by carrier by at least two model configurations.
- Record accuracy deltas and the error-type table for each cell.

## Phase 4: mitigations (late November)

- [done] The four defenses from the proposal are built and tested in `defenses.py`:
  detection, quarantine, input isolation, provenance tagging, plus a human-in-the-loop
  checkpoint. `scripts/run_mitigations.py` scores the residual risk per defense.
- [done, offline] On the synthetic case the model-independent pair (detection +
  quarantine) returns every injected condition to the 100 percent baseline with no
  false positives; defense-in-depth also escalates the flagged answers. See
  `results/mitigations.md`.
- [pending real run] Re-run the mitigations matrix on the real cases with a live model.
  The model-dependent defenses (isolation, provenance) can only be measured there; the
  mock does not read prompt framing, which the report states explicitly.

## Phase 5: report and release (early December)

- Write the report, at least six pages: goal, scope, data and chain of custody,
  methodology with exact commands, results, the mitigations pass, and the FRE 702/707
  plus Daubert reliability section. Add the AI appendix.
- Finalize the public GitHub repo (code, hashes, download instructions, not corpus or
  reusable payloads). Do a clean-clone reproducibility run.
- Submit by December 11.

## Open decisions

- Which model provider for the pipeline (Anthropic, OpenAI, or a local model). The
  harness already supports mock, Anthropic, and OpenAI; a local option can be added.
- How many model configurations to include in the matrix (two is the minimum from the
  proposal).
