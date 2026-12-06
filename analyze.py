"""Task-level descriptive statistics and paired exact McNemar comparisons."""
import argparse
import csv
import math
from statistics import mean
import os
from common import *
os.environ.setdefault('MPLCONFIGDIR', str(ROOT/'.mplconfig'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
COLORS={'cheap':'#2378ad','strong':'#ce7134'}
plt.rcParams.update({'font.size':12,'axes.titlesize':16,'figure.dpi':150})

def csv_write(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)

def analyze(rows,out,charts):
    out.mkdir(parents=True,exist_ok=True); charts.mkdir(parents=True,exist_ok=True)
    flat=[{k:v for k,v in r.items() if k not in ('history','checks','final_answer')} for r in rows]
    csv_write(out/'per-task.csv',flat); write_json(out/'per-task.json',rows)
    summary=[]; paired=[]; curves=[]
    models=[m for m in COLORS if any(r['model']==m for r in rows)]
    for model in models:
        baseline={r['task']:r for r in rows if r['model']==model and r['arm']=='plain'}
        for arm in ARMS:
            group=[r for r in rows if r['model']==model and r['arm']==arm]
            n=len(group); lo,hi=wilson(sum(r['full_pass'] for r in group),n)
            s=dict(model=model,arm=arm,n=n,full_pass=mean(r['full_pass'] for r in group),ci_low=lo,ci_high=hi)
            for key in ('visible_pass','content_pass','score','attempts','seconds'): s[key]=mean(r[key] for r in group)
            s['tokens_per_task']=mean(r['total_prompt_tokens']+r['total_completion_tokens'] for r in group)
            summary.append(s)
            if arm!='plain':
                wins=sum(r['full_pass'] and not baseline[r['task']]['full_pass'] for r in group)
                losses=sum(not r['full_pass'] and baseline[r['task']]['full_pass'] for r in group)
                d=wins+losses
                p=min(1.,2*sum(math.comb(d,k) for k in range(min(wins,losses)+1))/2**d) if d else 1.
                paired.append(dict(model=model,arm=arm,n=n,wins=wins,losses=losses,difference=(wins-losses)/n,mcnemar_exact_p=p))
            if arm in ARMS[2:]:
                for attempt in range(1,4):
                    passed=sum(any(a['grade']['full_pass'] for a in r['history'][:attempt]) for r in group)
                    final_at=sum(r['history'][min(attempt,len(r['history']))-1]['grade']['full_pass'] for r in group)
                    curves.append(dict(model=model,arm=arm,attempt=attempt,n=n,cumulative_full_pass=passed/n,current_full_pass=final_at/n))
    csv_write(out/'summary.csv',summary); csv_write(out/'paired-vs-plain.csv',paired); csv_write(out/'attempts-curve.csv',curves)
    subtitle='; '.join(f'{m}: n={next(s["n"] for s in summary if s["model"]==m)} tasks/arm' for m in models)
    def canvas(title):
        fig,ax=plt.subplots(figsize=(12,7)); fig.suptitle(title); ax.set_title(subtitle,fontsize=12); return fig,ax
    def save(fig,name):
        fig.tight_layout(rect=(0,0,1,.94)); fig.savefig(charts/name,dpi=150); plt.close(fig)
    fig,ax=canvas('Full contract pass rate')
    x=np.arange(5); width=.8/len(models)
    for j,m in enumerate(models):
        ss=[s for s in summary if s['model']==m]; y=np.array([s['full_pass'] for s in ss])
        ax.bar(x-.4+width/2+j*width,y,width,label=m,color=COLORS[m],yerr=[np.maximum(0,y-[s['ci_low'] for s in ss]),np.maximum(0,np.array([s['ci_high'] for s in ss])-y)],capsize=4)
    ax.set_xticks(x,ARMS,rotation=12); ax.set_ylim(0,1.05); ax.set_ylabel('Full pass (Wilson 95% CI)'); ax.legend(); save(fig,'full-pass.png')
    fig,ax=canvas('Visible versus hidden content constraints')
    width=.8/(2*len(models))
    for j,m in enumerate(models):
        ss=[s for s in summary if s['model']==m]
        for k,metric in enumerate(('visible_pass','content_pass')):
            ax.bar(x-.4+width/2+(j*2+k)*width,[s[metric] for s in ss],width,label=f'{m}: {metric}',color=COLORS[m],alpha=1 if k==0 else .45,hatch='' if k==0 else '//')
    ax.set_xticks(x,ARMS,rotation=12); ax.set_ylim(0,1.05); ax.set_ylabel('Pass rate'); ax.legend(fontsize=12); save(fig,'visible-vs-content.png')
    fig,ax=canvas('Cumulative full pass by call budget (ever passed)')
    for m in models:
        for arm,style in zip(ARMS[2:],(':','--','-')):
            cc=[c for c in curves if c['model']==m and c['arm']==arm]
            ax.plot([1,2,3],[c['cumulative_full_pass'] for c in cc],style,marker='o',color=COLORS[m],label=f'{m}: {arm}')
    ax.set_xticks([1,2,3]); ax.set_ylim(0,1.05); ax.set_xlabel('Model calls (early stops carried forward)'); ax.set_ylabel('Fraction ever passing full contract'); ax.legend(); save(fig,'attempts-curve.png')
    fig,ax=canvas('Inference tokens versus full contract pass')
    for s in summary:
        ax.scatter(s['tokens_per_task'],s['full_pass'],color=COLORS[s['model']])
        ax.annotate(f'{s["model"]}: {s["arm"]}',(s['tokens_per_task'],s['full_pass']),xytext=(0,12+ARMS.index(s['arm'])*16),textcoords='offset points',fontsize=12,ha='center',arrowprops={'arrowstyle':'-','color':COLORS[s['model']]})
    ax.margins(x=.25); ax.set_ylim(-.05,1.3); ax.set_xlabel('Prompt + completion tokens/task (including reused calls)'); ax.set_ylabel('Full pass rate'); save(fig,'cost-vs-quality.png')
    fig,ax=canvas('Digest experiment headline'); ax.axis('off')
    cells=[[s['model'],s['arm'],f'{s["full_pass"]:.0%} [{s["ci_low"]:.0%}, {s["ci_high"]:.0%}]',f'{s["visible_pass"]:.0%}',f'{s["content_pass"]:.0%}',f'{s["attempts"]:.2f}',f'{s["tokens_per_task"]:.0f}',f'{s["seconds"]:.1f}'] for s in summary]
    table=ax.table(cellText=cells,colLabels=['Model','Arm','Full [95% CI]','Visible','Content','Attempts','Tokens/task','Sec/task'],loc='upper center',cellLoc='center')
    table.auto_set_font_size(False); table.set_fontsize(12); table.auto_set_column_width(range(8)); table.scale(1,2)
    fig.canvas.draw()
    from matplotlib.transforms import Bbox
    renderer=fig.canvas.get_renderer()
    bounds=Bbox.union([table.get_window_extent(renderer),ax.title.get_window_extent(renderer),fig._suptitle.get_window_extent(renderer)]).transformed(fig.dpi_scale_trans.inverted())
    fig.savefig(charts/'headline.png',dpi=150,bbox_inches=bounds.expanded(1.02,1.06)); plt.close(fig)
    return summary

def main():
    p=argparse.ArgumentParser(); p.add_argument('--limit',type=int); p.add_argument('--models',nargs='+',choices=COLORS,default=list(COLORS)); a=p.parse_args()
    label=f'smoke-{a.limit}' if a.limit else 'full'
    rows=[]
    for m in dict.fromkeys(a.models):
        manifest=json.loads((ROOT/'runs'/label/f'{m}-manifest.json').read_text())
        if not manifest['complete']: raise ValueError('Refusing to analyze incomplete run')
        rows.extend(json.loads((ROOT/'runs'/label/f'{m}.json').read_text()))
    analyze(rows,ROOT/'results'/label,ROOT/'charts'/label)
if __name__=='__main__': main()
