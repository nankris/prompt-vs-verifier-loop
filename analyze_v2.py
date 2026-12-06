"""v2 analysis: 80 digest tasks, Qwen3-4B, ref (temp 0) + s1..s3 (temp 0.7). Works on partial data
(pooled stats use tasks complete in every listed run). Writes results/v2/*.csv, charts/v2/*.png."""
import csv, json, glob, math, random, re
from math import comb
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parent; OUT = ROOT/'results/v2'; CH = ROOT/'charts/v2'; CH.mkdir(parents=True, exist_ok=True)
ARMS = ['plain', 'designed-prompt', 'self-critique', 'partial-verifier', 'full-verifier']; SAMPLED = ['s1', 's2', 's3']
COL = dict(zip(ARMS, ['#9e9e9e', '#1f77b4', '#9467bd', '#ff7f0e', '#2ca02c']))
R = [json.load(open(f)) for f in sorted(glob.glob(str(OUT/'per-task/*.json')))]
by = {(r['run'], r['arm'], r['task']): r for r in R}
runs = [x for x in ['ref'] + SAMPLED if any(r['run'] == x for r in R)]
tasks = sorted({r['task'] for r in R})
def complete(rs): return [t for t in tasks if all((x, a, t) in by for x in rs for a in ARMS)]
def wilson(k, n, z=1.96):
    if not n: return 0, 0
    p = k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return max(0, c-h), min(1, c+h)
def mcnemar(b, c):
    n = b+c
    return 1.0 if n == 0 else min(1.0, 2*sum(comb(n, i) for i in range(min(b, c)+1))/2**n)
def boot(v, B=5000, seed=0):
    rng = random.Random(seed); k = list(v); n = len(k)
    ms = sorted(sum(v[rng.choice(k)] for _ in range(n))/n for _ in range(B)); return ms[int(.025*B)], ms[int(.975*B)-1]
def signflip(d, B=20000, seed=0):
    rng = random.Random(seed); obs = abs(sum(d)); return sum(abs(sum(x if rng.random() < .5 else -x for x in d)) >= obs-1e-12 for _ in range(B))/B
def fenced(r): return r['final_answer'].lstrip().startswith('```')
def w(name, rows):
    if not rows: return
    with open(OUT/name, 'w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
per_run = []
for x in runs:
    ts = complete([x])
    for a in ARMS:
        rs = [by[x, a, t] for t in ts]; n = len(rs)
        if not n: continue
        k = sum(r['full_pass'] for r in rs); lo, hi = wilson(k, n)
        per_run.append(dict(run=x, arm=a, n=n, full_pass=k/n, ci_low=lo, ci_high=hi, visible_pass=sum(r['visible_pass'] for r in rs)/n,
            content_pass=sum(r['content_pass'] for r in rs)/n, attempts=sum(r['attempts'] for r in rs)/n,
            tokens_per_task=sum(r['total_prompt_tokens']+r['total_completion_tokens'] for r in rs)/n, fenced_final=sum(fenced(r) for r in rs)/n))
w('per-run-summary.csv', per_run)
sr = [x for x in SAMPLED if x in runs]; pt = complete(sr) if sr else []
pooled = []
for a in ARMS:
    if not pt: break
    pj = {t: sum(by[x, a, t]['full_pass'] for x in sr)/len(sr) for t in pt}; lo, hi = boot(pj)
    rs = [by[x, a, t] for x in sr for t in pt]; rates = [sum(by[x, a, t]['full_pass'] for t in pt)/len(pt) for x in sr]
    m = sum(pj.values())/len(pt)
    pooled.append(dict(arm=a, tasks=len(pt), runs=len(sr), task_runs=len(rs), full_pass=m, ci_low=lo, ci_high=hi,
        visible_pass=sum(r['visible_pass'] for r in rs)/len(rs), content_pass=sum(r['content_pass'] for r in rs)/len(rs),
        run_min=min(rates), run_max=max(rates), attempts=sum(r['attempts'] for r in rs)/len(rs),
        tokens_per_task=sum(r['total_prompt_tokens']+r['total_completion_tokens'] for r in rs)/len(rs),
        fenced_final=sum(fenced(r) for r in rs)/len(rs), tasks_always_pass=sum(v == 1 for v in pj.values()), tasks_never_pass=sum(v == 0 for v in pj.values())))
w('pooled-sampled.csv', pooled)
PAIRS = [('plain', a) for a in ARMS[1:]] + [('designed-prompt', 'partial-verifier'), ('designed-prompt', 'full-verifier'), ('partial-verifier', 'full-verifier')]
paired = []
for x in runs:
    ts = complete([x])
    for b, c in PAIRS:
        wins = sum(by[x, c, t]['full_pass'] and not by[x, b, t]['full_pass'] for t in ts); loss = sum(by[x, b, t]['full_pass'] and not by[x, c, t]['full_pass'] for t in ts)
        paired.append(dict(scope=x, base=b, arm=c, tasks=len(ts), wins=wins, losses=loss, diff=(wins-loss)/len(ts) if ts else 0, p=mcnemar(wins, loss), ci_low='', ci_high='', test='McNemar exact'))
for b, c in PAIRS:
    if not pt: break
    d = {t: sum(by[x, c, t]['full_pass']-by[x, b, t]['full_pass'] for x in sr)/len(sr) for t in pt}; lo, hi = boot(d)
    paired.append(dict(scope='pooled s1-s3', base=b, arm=c, tasks=len(pt), wins=sum(v > 0 for v in d.values()), losses=sum(v < 0 for v in d.values()),
        diff=sum(d.values())/len(pt), p=signflip(list(d.values())), ci_low=lo, ci_high=hi, test='per-task sign-flip permutation + task bootstrap CI'))
w('paired.csv', paired)
# attempts curve (cumulative pass by attempt, pooled sampled + ref) and self-critique stamp
curve, stamp = [], []
for scope, rs_ in [('ref', ['ref']), ('pooled s1-s3', sr)]:
    ts = complete(rs_) if rs_ else []
    for a in ARMS[2:]:
        rows = [by[x, a, t] for x in rs_ for t in ts]
        for k in (1, 2, 3):
            ok = sum(any(h['grade']['full_pass'] for h in r['history'][:k] if not h['accepted_ok']) or (r['attempts'] < k and r['full_pass']) for r in rows)
            curve.append(dict(scope=scope, arm=a, attempt=k, n=len(rows), cumulative_full_pass=ok/len(rows) if rows else 0))
    sc = [by[x, 'self-critique', t] for x in rs_ for t in ts]
    said_ok = [r for r in sc if any(h['accepted_ok'] for h in r['history'])]
    stamp.append(dict(scope=scope, n=len(sc), said_ok=len(said_ok), said_ok_but_failed=sum(not r['full_pass'] for r in said_ok),
                      draft_failed=sum(not r['history'][0]['grade']['full_pass'] for r in sc), revised=sum(r['attempts'] > 1 and not any(h['accepted_ok'] for h in r['history']) for r in sc)))
w('attempts-curve.csv', curve); w('self-critique-ok.csv', stamp)
# sources: v1 tasks vs new v2 tasks
src = []
for scope, rs_ in [('ref', ['ref']), ('pooled s1-s3', sr)]:
    ts = complete(rs_) if rs_ else []
    for name, sel in [('v1 tasks (40)', [t for t in ts if not t.startswith('digest_v2_')]), ('new v2 tasks (40)', [t for t in ts if t.startswith('digest_v2_')])]:
        for a in ARMS:
            rows = [by[x, a, t] for x in rs_ for t in sel]
            if rows: src.append(dict(scope=scope, tasks=name, arm=a, n=len(rows), full_pass=sum(r['full_pass'] for r in rows)/len(rows)))
w('by-task-source.csv', src)
# ---- charts
if pooled:
    ref = {r['arm']: r for r in per_run if r['run'] == 'ref'}
    cells = [[p['arm'], f"{100*ref[p['arm']]['full_pass']:.1f}% (n={ref[p['arm']]['n']})" if p['arm'] in ref else '-', f"{100*p['full_pass']:.1f}%",
              f"{100*p['ci_low']:.0f}-{100*p['ci_high']:.0f}%", f"{100*p['run_min']:.0f}-{100*p['run_max']:.0f}%", f"{100*p['visible_pass']:.0f}% / {100*p['content_pass']:.0f}%",
              f"{p['attempts']:.2f}", f"{p['tokens_per_task']:,.0f}"] for p in pooled]
    cols = ['arm', 'temp 0 full pass', 'temp 0.7 pooled\nfull pass', 'pooled 95% CI\n(task bootstrap)', 'range across\n3 runs', 'visible / content\n(pooled)', 'calls/task', 'tokens/task']
    fig, ax = plt.subplots(figsize=(13, 2.5)); ax.axis('off')
    t = ax.table(cellText=cells, colLabels=cols, loc='center', cellLoc='center', colWidths=[0.15, 0.13, 0.11, 0.12, 0.1, 0.13, 0.08, 0.08]); t.auto_set_font_size(False); t.set_fontsize(9); t.scale(1, 2.1)
    fig.savefig(CH/'headline.png', dpi=160, bbox_inches='tight'); plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 4.4)); width = 0.15; labels = runs + ['pooled']
    for i, a in enumerate(ARMS):
        vals = [100*next(r['full_pass'] for r in per_run if r['run'] == x and r['arm'] == a) for x in runs] + [100*pooled[i]['full_pass']]
        xs = [k+(i-2)*width for k in range(len(labels))]; ax.bar(xs, vals, width, color=COL[a], label=a)
        ax.errorbar(xs[-1], vals[-1], yerr=[[vals[-1]-100*pooled[i]['ci_low']], [100*pooled[i]['ci_high']-vals[-1]]], color='k', capsize=3)
    ax.set_xticks(range(len(labels))); ax.set_xticklabels(['temp 0 (ref)' if x == 'ref' else ('pooled s1-s3' if x == 'pooled' else f'temp 0.7 {x}') for x in labels])
    ax.set_ylim(0, 105); ax.set_ylabel('full-contract pass %'); ax.set_title(f'Qwen3-4B, {len(pt)} digest tasks: full pass per run'); ax.legend(fontsize=8, ncol=3, loc='lower right')
    fig.tight_layout(); fig.savefig(CH/'full-pass-by-run.png', dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    for p in pooled:
        ax.errorbar(p['tokens_per_task'], 100*p['full_pass'], yerr=[[100*(p['full_pass']-p['ci_low'])], [100*(p['ci_high']-p['full_pass'])]], fmt='o', color=COL[p['arm']], capsize=4, ms=9)
        ax.annotate(p['arm'], (p['tokens_per_task'], 100*p['full_pass']), xytext=(8, 4), textcoords='offset points', fontsize=8)
    ax.set_xlabel('tokens per task (prompt + completion)'); ax.set_ylabel('pooled full pass % (95% CI)'); ax.set_ylim(40, 100)
    ax.set_title('Cost vs quality, pooled temp-0.7 runs'); fig.tight_layout(); fig.savefig(CH/'cost-vs-quality.png', dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    for a in ARMS[2:]:
        for scope, ls in [('ref', '--'), ('pooled s1-s3', '-')]:
            pts = [c for c in curve if c['arm'] == a and c['scope'] == scope]
            ax.plot([c['attempt'] for c in pts], [100*c['cumulative_full_pass'] for c in pts], ls, marker='o', color=COL[a], label=f'{a} ({scope})')
    ax.set_xticks([1, 2, 3]); ax.set_xlabel('model calls allowed'); ax.set_ylabel('cumulative full pass %'); ax.set_title('Does the loop repair? Cumulative pass by attempt')
    ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(CH/'attempts-curve.png', dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar([i-0.2 for i in range(5)], [100*p['visible_pass'] for p in pooled], 0.4, label='visible checks (format)', color='#1f77b4')
    ax.bar([i+0.2 for i in range(5)], [100*p['content_pass'] for p in pooled], 0.4, label='content checks', color='#ff7f0e')
    ax.set_xticks(range(5)); ax.set_xticklabels([p['arm'] for p in pooled], fontsize=8); ax.set_ylim(0, 105); ax.set_ylabel('% of task-runs')
    ax.set_title('Visible vs content pass, pooled temp-0.7 runs'); ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(CH/'visible-vs-content.png', dpi=160); plt.close(fig)
for n in ['per-run-summary.csv', 'pooled-sampled.csv', 'paired.csv', 'attempts-curve.csv', 'self-critique-ok.csv', 'by-task-source.csv']:
    if (OUT/n).exists(): print('==', n); print((OUT/n).read_text())
