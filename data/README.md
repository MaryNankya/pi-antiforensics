# Data

## Synthetic demo (committed)

`synthetic/case_demo/documents/` holds fictional evidence used by the offline demo.
Safe to commit.

## Real NIST cases (not committed)

Do not commit the raw forensic images or extracted corpus. The repo ships the code,
the hashes, and download instructions only.

Expected layout once you add a case:

```
data/hacking_case/
  images/        the raw image parts (SCHARDT.001 .. .008, SCHARDT.LOG)  [gitignored]
  documents/     text artifacts you extract from the image (*.txt)       [gitignored]

data/data_leakage_case/
  images/        pc.E01 .. pc.E04, rm#*.E01, leakage-answers.pdf          [gitignored]
  documents/     extracted text artifacts (*.txt)                         [gitignored]
```

Steps:

1. Download each case from the course-share mirror (the authoritative SHA-256 manifest
   lives there; the mirror tracks cfreds.nist.gov).
2. Hash what you downloaded and record it:
   `python scripts/make_manifest.py data/hacking_case/images --out results/hacking_manifest`
   then paste the values into `config/cases.yaml`.
3. Extract text artifacts (Autopsy, bulk_extractor, or similar) into the case's
   `documents/` folder. The pipeline reads `*.txt` from there.
4. Write the case's question set in `protocol/questions_<case>.yaml` from the published
   answer key.
