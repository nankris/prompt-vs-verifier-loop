# Plain prompt versus verifier loops

An experiment comparing prompt design, self-critique, and deterministic verifier feedback on fictional constrained digest tasks.

**Write-up:** *A Better Prompt Beat My Verifier Loop Once. Over Three Runs, It Didn't* (draft, not yet published) on [Tech in General](https://nandigamharikrishna.substack.com); the [draft](blog/DRAFT.md) is included here.

## Question

Can a designed prompt or a feedback loop improve adherence to a digest's JSON and lexical constraints, and does partial feedback leave content failures unresolved?

## Setup

The initial CPU run used Qwen3-0.6B and Qwen3-4B-Instruct-2507, with 40 fictional digest tasks per arm. The follow-up used Qwen3-4B-Instruct-2507 Q4_K_M on a shared CPU machine, 80 tasks, a temperature-0 reference and 3 sampled runs at temperature 0.7. Sampled calls use seeds derived from run, task and arm; the reference uses seed 20261109. The output limit was 500 tokens. Details are in [the draft](blog/DRAFT.md) and [the runner](run_v2.py).

The five arms are a plain prompt, a designed checklist prompt, self-critique, a partial verifier providing format feedback, and a full verifier providing feedback on all checked constraints. Loops allow up to 3 calls. A self-review of exactly `OK` keeps the previous answer. Partial feedback hides content-check failures, although the constraints remain in the task prompt.

## Results

Pooled sampled full-contract pass rates below are copied from [results/v2/pooled-sampled.csv](results/v2/pooled-sampled.csv); its fractions are shown without conversion. Each arm covers 80 tasks across 3 runs.

| Arm | Full pass fraction |
| --- | ---: |
| Plain | 0.825 |
| Designed prompt | 0.8833333333333334 |
| Self-critique | 0.8041666666666666 |
| Partial verifier | 0.9333333333333333 |
| Full verifier | 0.9125 |

The greedy initial results, including the smaller model, are in [results/full/summary.csv](results/full/summary.csv). Pairwise comparisons and uncertainty estimates are in [results/v2/paired.csv](results/v2/paired.csv).

## Reproduce

The committed per-task records support CPU-only analysis without inference or the external harness. From a fresh clone with Python installed:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python analyze_v2.py
```

This rewrites `results/v2/*.csv` and `charts/v2/*.png`; run in a copy if you want to retain the committed files. Installation requires access to the packages; analysis itself is offline and uses CPU only.

Generating new model responses and running the older analysis and tests additionally require the original `eval-harness` directory, including its `harness` package and `tasks/suite.jsonl`, which is not included here. Set `EVAL_HARNESS_DIR` to its local path. The harness's configured OpenAI-compatible local servers and model files must be available before inference; inspect its backend configuration and set up the servers for your environment. No paid API is required; GPU use depends on your server configuration. The exact original harness revision and model files are not recorded here, so independent regeneration is not fully reproducible from this repository alone.

```sh
export EVAL_HARNESS_DIR='<local path to eval-harness>'
python -m unittest discover -s tests -v
python run_v2.py --worker 0 --workers 1 --label new-run
```

The latter writes new outputs under `results/new-run`; it requires running local inference servers and can take substantial time. `run_all.sh` runs the initial experiment and analysis and writes to the existing `runs/full`, `results/full`, and `charts/full` locations. Back up those artifacts before using it.

## Repository layout

- `run.py`, `run_v2.py`, `common.py`: experiment runners and grading interface.
- `analyze_v2.py`, `analyze.py`, `extra_analysis.py`: analysis and charts.
- `tasks/`: original fictional task builders and generated task records used in the follow-up.
- `runs/`, `results/`, `charts/`: recorded outputs and derived tables and charts.
- `tests/`: offline checks using a fake model client; `blog/`: write-up draft.

## Licences

Code is under the [MIT licence](LICENSE). [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) and [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) are listed under Apache-2.0 on their model cards. The fictional digest tasks are original experiment material, not a named external dataset; the earlier suite is part of the separately required harness and its redistribution terms have not been established here. Model weights, model caches and the external harness and its task suite are not redistributed. Recorded task results, including model responses, are included.

## Caveats

These are synthetic, narrow tasks and deterministic checks measure contract compliance, not factuality, usefulness or semantic coverage. The initial results are a single greedy run; the sampled follow-up uses the same tasks across runs, and comparisons are exploratory without multiplicity correction. The smaller model was not rerun in the follow-up. Partial and full verifier results in the initial larger-model run were identical, limiting what it says about partial-checker gaming. Self-critique often accepted failing drafts. The full verifier is an upper bound for this unusually checkable task. Raw inference caches are absent, and the external harness revision, task-suite rights, and precise hardware are not recorded; confirm those before treating model regeneration or redistribution rights as settled.
