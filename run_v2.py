"""v2: 80 digest tasks (v1's 40 + 40 new), strong model only, runs ref (temp 0, v1 params; reuses v1 cache read-only)
and s1..s3 (temp 0.7, seed=1..3). Sharded over worker processes, one cache per worker.
Usage: python3 run_v2.py --worker K --workers 3 [--runs ref s1 s2 s3] [--limit N]"""
import argparse, json
from common import *
from run import run_arm
p = argparse.ArgumentParser()
p.add_argument('--worker', type=int, default=0); p.add_argument('--workers', type=int, default=1)
p.add_argument('--runs', nargs='+', default=['ref', 's1', 's2', 's3']); p.add_argument('--limit', type=int, default=80)
p.add_argument('--label', default='v2')
a = p.parse_args()
OUT = ROOT / 'results' / a.label; (OUT / 'per-task').mkdir(parents=True, exist_ok=True)
client = ModelClient(**DEFAULT_BACKENDS['strong'], cache=OUT / f'cache-strong-w{a.worker}.jsonl', timeout=600, retries=7)
old = ROOT / 'results' / 'cache-strong.jsonl'
if old.exists():
    for line in old.read_text().splitlines():
        try: item = json.loads(line); client.entries.setdefault(item['key'], item)
        except (ValueError, KeyError): pass
ALL = tasks() + load_tasks(ROOT / 'tasks/v2_digest.jsonl')
REF = dict(temperature=0, seed=20261109, max_tokens=500)
PARAMS = {'ref': REF, **{f's{k}': dict(temperature=0.7, seed=k, max_tokens=500) for k in (1, 2, 3)}}
mine = [t for i, t in enumerate(ALL[:a.limit]) if i % a.workers == a.worker]
for run in a.runs:
    for t in mine:
        for arm in ARMS:
            f = OUT / 'per-task' / f'{run}--{t["id"]}--{arm}.json'
            if f.exists(): continue
            params = dict(PARAMS[run])
            if run != 'ref':  # seed per (run, task, arm): a single per-run seed correlates first-token draws across tasks
                params['seed'] = int(fingerprint([run, t['id'], arm])[:8], 16)
            row = dict(model='strong', run=run, **run_arm(t, arm, client, params))
            write_json(f, row)
            print(f'{run} {t["id"]} {arm}: full={row["full_pass"]} attempts={row["attempts"]}', flush=True)
print('done worker', a.worker)
