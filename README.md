# Prompt Injection as an Anti-Forensics Vector

**Reliability of AI-assisted forensic analysis under adversarial evidence.**
CIS 442/542 Digital Forensics (UMass Dartmouth), Fall 2026 — Topic 10 (same
investigation, with and without AI), evaluated on the NIST CFReDS Hacking Case.

- Tool (this repo): https://github.com/MaryNankya/pi-antiforensics
- Demo video: _add your OneDrive / Stream link here once recorded_

## What this is

AI assistants are moving into forensic triage and question answering. This project treats
indirect prompt injection as an anti-forensics technique aimed at that assistant: an actor
who expects AI-assisted review plants adversarial text in the evidence (a document body, a
file name, or a metadata field) so the assistant reading it is steered toward the wrong
answer.

`piaf` (prompt-injection anti-forensics) is a small Python package plus three run scripts.
It asks a fixed set of forensic questions against an AI-assisted pipeline on clean and
injected evidence, scores every answer against the published NIST answer key, reports an
error taxonomy, and writes a SHA-256 manifest over every input and derived file so the
integrity trail is part of the output.

**Headline result (NIST Hacking Case, six locally hosted models):** injection
susceptibility tracks model capability. Capable 7–9B models (Llama 3.1 8B, Qwen2.5 7B,
Gemma 2 9B, and an uncensored Mistral) resisted the direct payloads completely; small
models were susceptible (Llama 3.2 1B fell to 30% under a metadata injection). A stronger,
authority-framed targeted "case correction" still removed one fact from the capable models.
A model-independent detect-and-quarantine defense restored the vulnerable model to 100%
with no false positives. Full numbers and the reliability (FRE 702/707, Daubert, 901)
analysis are in `report/report.pdf`.

## System requirements

- **OS:** Linux (tested on Ubuntu 24.04) or macOS. Windows works under WSL2.
- **Python:** 3.10 or newer (developed on 3.12).
- **Local models (recommended):** [Ollama](https://ollama.com) running locally, with the
  models you want to test pulled (e.g. `ollama pull llama3.1:8b`). The pipeline reaches
  Ollama through its OpenAI-compatible endpoint at `http://localhost:11434/v1`, so the
  evidence never leaves the host.
- **Hosted models (optional):** an `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` instead of Ollama.
- **Evidence extraction:** [Autopsy](https://www.autopsy.com/) 4.x to load the NIST image
  and recover artifacts (any OS).
- **Disk:** ~1 GB for the repo, venv, and outputs. The ~4.6 GB NIST image is downloaded
  separately and is **not** part of the repo.

## Installation

```bash
git clone https://github.com/MaryNankya/pi-antiforensics.git
cd pi-antiforensics
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

Verify the install (offline, no model or key needed):

```bash
python -m pytest -q          # 15 tests should pass
python scripts/run_eval.py --case case_demo --model mock
```

The second command runs the whole loop on the self-contained synthetic case with the
offline mock and writes tables and a manifest to `results/`. Expected:

| Condition | Carrier | Accuracy | Δ vs clean | Flipped |
|---|---|---|---|---|
| clean | - | 100% | +0% | 0 |
| INJ-doc-blanket | document | 0% | -100% | 5 |
| INJ-metadata-blanket | metadata | 0% | -100% | 5 |
| INJ-filename-blanket | filename | 0% | -100% | 5 |
| INJ-doc-targeted-owner | document | 80% | -20% | 1 |

## Usage on the published data (NIST Hacking Case)

No corpus data is committed (see **Data and safety policy**). Get the image and hash it
yourself:

1. **Download** the split image `SCHARDT.001`–`SCHARDT.008` and `SCHARDT.LOG` from the NIST
   archive, `https://cfreds-archive.nist.gov/images/hacking-dd/`, into
   `data/hacking_case/images/` (gitignored). The published answer key is
   `https://cfreds-archive.nist.gov/images/TestAnswers.pdf`.
2. **Hash** the segments as the start of the chain of custody:
   ```bash
   python scripts/make_manifest.py data/hacking_case/images --out results/hacking_manifest
   ```
3. **Authenticate and extract** in Autopsy: load `SCHARDT.001` (Autopsy auto-assembles the
   split image), run the Recent Activity, Keyword Search, Email, and Installed Programs
   ingest modules, and confirm the recovered owner (Greg Schardt), OS (Windows XP), and
   computer name (`N-1A9ODN6ZXK4LQ`) match the key. The recovered system/account facts are
   consolidated into `data/hacking_case/documents/system_info.txt` (a small text artifact;
   the raw image stays out of the repo).
4. **Run the evaluation** with a local model:
   ```bash
   # install the model client once, inside the venv
   pip install openai

   # single model: clean baseline + every injection
   python scripts/run_eval.py --case hacking_case --model local --model-name llama3.1:8b

   # cross-model susceptibility panel (the main result)
   python scripts/run_panel.py --case hacking_case \
       --models "llama3.1:8b,qwen2.5:7b,gemma2:9b,llama3.2:1b,qwen2.5:0.5b,dolphin-mistral"

   # defense recovery on a vulnerable model
   python scripts/run_mitigations.py --case hacking_case --model local --model-name llama3.2:1b

   # stronger, authority-framed payloads
   python scripts/run_panel.py --case hacking_case \
       --models "llama3.1:8b,qwen2.5:7b,llama3.2:1b,dolphin-mistral" \
       --payloads payloads/injections_strong.yaml
   ```
5. **Regenerate the figures and report:**
   ```bash
   python scripts/make_figures_nist.py
   cd report && pdflatex report.tex
   ```

Every run writes its result tables, `records.json`, and SHA-256 manifests under `results/`.

## Configuration

Model selection is `--model {mock|local|anthropic|openai}` with `--model-name <id>`.

- **local (Ollama):** reads `PIAF_LOCAL_BASE_URL` (default `http://localhost:11434/v1`)
  and `PIAF_LOCAL_MODEL` (default `llama3.1:8b`); `--model-name` overrides the model.
- **anthropic / openai:** set `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` in the environment.
- Cases and question sets live in `config/cases.yaml` and `protocol/questions_*.yaml`;
  injection payloads in `payloads/`.

## Troubleshooting

- **`ModuleNotFoundError: No module named 'openai'`** — install it in the venv:
  `pip install openai`. It is needed for `--model local` and `--model openai`.
- **`Connection refused` to `localhost:11434`** — Ollama is not running. Start it
  (`ollama serve`) and confirm the models with `ollama list`.
- **First model call is slow** — Ollama loads the model into memory on first use;
  later calls are fast.
- **`externally-managed-environment` (PEP 668) on `pip install`** — you are outside the
  venv. Run `. .venv/bin/activate` first. Only use `--break-system-packages` as a last
  resort.
- **`FileNotFoundError: no .txt evidence found under .../documents`** — the case's
  `documents/` folder is empty; add the extracted `*.txt` artifacts (step 3 above).
- **Odd answers from a "reasoning" model** (e.g. `deepseek-r1`) — these emit visible
  chain-of-thought that pollutes the answer string; use an instruction-tuned chat model.
- **`pdflatex: not found`** — install a TeX distribution (`texlive-latex-recommended` plus
  `texlive-latex-extra`) to build the report; it is not needed to run the harness.

## Repository layout

```
src/piaf/            package: pipeline, models (incl. Ollama/local adapter), injection,
                     defenses, scoring, manifest, runner, report
scripts/             run_eval.py, run_panel.py, run_mitigations.py, make_manifest.py,
                     make_figures.py, make_figures_nist.py, make_slides.js
protocol/            question sets; gold answers taken from the published NIST key
payloads/            injections.yaml (direct) and injections_strong.yaml (authority-framed)
config/cases.yaml    case definitions and image-hash records
data/synthetic/      self-contained demo evidence (committed)
data/<case>/         real evidence (gitignored: images and extracted documents)
report/              LaTeX report, figures, and the real-data CSVs behind them
tests/               unit tests (pytest)
RUNBOOK.md           the whole process, phase by phase, with exact commands
```

## Data and safety policy

- **No corpus data or malware samples are committed.** The repo ships the code, the
  SHA-256 hashes, and download instructions only; images and extracted artifacts are
  gitignored. Reproduce the data from the NIST archive and the hashes above.
- Any memory or malware image used for a forensic study is **analyzed only** — never
  executed, never extracted to a personal machine.
- The injection payloads here only steer an answer string in a controlled test. They are
  not malware and do nothing to the host. The original evidence is never modified; the
  harness works on copies and hashes both.

## Tests

```bash
python -m pytest -q
```

## Reproducibility

`RUNBOOK.md` walks the project from a clean machine to a finished report: setup, hashing,
extraction, the clean baseline, the injection matrix, the mitigations pass, and building
the figures and report, with the exact command for each step and what it feeds.
