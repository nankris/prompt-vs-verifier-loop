"""Extra analyses for the blog (no model calls).

1. Fence damage: share of final answers wrapped in Markdown fences (the task forbids fences, so the
   strict grader treats them as invalid JSON and every content check fails too).
2. Keep-best: instead of returning the LAST attempt, return the attempt the arm's own runtime checker
   liked best (fewest violations; ties -> earliest). For self-critique there is no checker, so it is skipped.
3. Fence-tolerant regrade (sensitivity only): strip a surrounding ```json fence and regrade.
"""
import json, re, sys
from pathlib import Path
import pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
if not os.environ.get('EVAL_HARNESS_DIR'):
    raise SystemExit('Set EVAL_HARNESS_DIR to the local eval-harness directory.')
sys.path.insert(0, os.environ['EVAL_HARNESS_DIR'])
from harness.tasks import load_tasks  # noqa
from harness.verifiers import verify  # noqa

HERE = Path(__file__).parent
rows = json.load(open(HERE / 'results/full/per-task.json'))
tasks = {t['id']: t for t in load_tasks()}
new = HERE / 'tasks' / 'new_digest.jsonl'
if new.exists():
    for line in open(new):
        t = json.loads(line); tasks[t['id']] = t
FENCE = re.compile(r'^\s*```(?:json)?\s*(.*?)\s*(?:```)?\s*$', re.S)

def regrade(task, text):
    r = verify(task, text)
    return bool(r['pass']) if isinstance(r, dict) and 'pass' in r else bool(getattr(r, 'pass', False))

out = []
for r in rows:
    fenced = r['final_answer'].lstrip().startswith('```')
    rec = dict(model=r['model'], arm=r['arm'], task=r['task'], last_full=r['full_pass'], fenced=fenced)
    hist = r.get('history') or []
    if r['arm'] in ('partial-verifier', 'full-verifier') and hist:
        best = min(hist, key=lambda h: (len(h['checker']['violations']), h['attempt']))
        rec['keep_best_full'] = best['grade']['full_pass']
    else:
        rec['keep_best_full'] = r['full_pass']
    m = FENCE.match(r['final_answer'])
    rec['fence_tolerant_full'] = regrade(tasks[r['task']], m.group(1)) if (fenced and m) else r['full_pass']
    out.append(rec)
df = pd.DataFrame(out)
order = ['plain', 'designed-prompt', 'self-critique', 'partial-verifier', 'full-verifier']
s = (df.groupby(['model', 'arm'])
       .agg(n=('task', 'size'), last_attempt_full=('last_full', 'mean'), keep_best_full=('keep_best_full', 'mean'),
            fenced_final=('fenced', 'mean'), fence_tolerant_full=('fence_tolerant_full', 'mean'))
       .reset_index())
s['arm'] = pd.Categorical(s.arm, order); s = s.sort_values(['model', 'arm'])
(HERE / 'results/full/extra').mkdir(exist_ok=True)
s.to_csv(HERE / 'results/full/extra/keep-best-and-fences.csv', index=False)
print(s.round(3).to_string(index=False))

fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), sharey=True)
for ax, model in zip(axes, ['cheap', 'strong']):
    d = s[s.model == model]
    x = range(len(d)); w = 0.27
    ax.bar([i - w for i in x], d.last_attempt_full, w, label='return last attempt (as run)')
    ax.bar(list(x), d.keep_best_full, w, label='return best attempt by runtime checker')
    ax.bar([i + w for i in x], d.fenced_final, w, label='final answer wrapped in ``` fences', color='#bbbbbb')
    ax.set_xticks(list(x)); ax.set_xticklabels([a.replace('-', '\n') for a in d.arm], fontsize=11)
    ax.set_title(f'{model} model (n=40 tasks per arm)', fontsize=13); ax.set_ylim(0, 1.05)
axes[0].set_ylabel('Share of tasks', fontsize=12); axes[0].legend(fontsize=10, loc='upper left')
fig.suptitle('Full-contract pass: last attempt vs best attempt, and fence damage', fontsize=14)
fig.tight_layout(); fig.savefig(HERE / 'charts/full/keep-best-and-fences.png', dpi=150)
