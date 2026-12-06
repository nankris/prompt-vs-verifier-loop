"""Serial, resumable local inference; never starts or stops shared servers."""
import argparse
import json
from datetime import datetime, timezone
from common import *


def run_arm(task, arm, client, params):
    messages = build_messages(task)
    if arm == 'designed-prompt':
        messages[-1]['content'] += '\nBefore answering, verify each item silently against this numbered checklist:\n' + '\n'.join(f'{i+1}. {text}' for i,text in enumerate(task['constraint_text'])) + '\nOutput JSON only.'
    attempts=[]
    answer=''
    for index in range(1, (1 if arm in ARMS[:2] else 3)+1):
        completion=client.complete(messages, params)
        output=strip_thinking(completion['output'])
        accepted=arm=='self-critique' and index>1 and output=='OK'
        if not accepted: answer=output
        result=grade(task,answer)
        errors=violations(task,result,partial=arm=='partial-verifier')
        # These evaluation grades are logged offline; self-critique never sees them.
        checker = {'kind':'self','ok':accepted} if arm=='self-critique' else {'kind':'visible' if arm=='partial-verifier' else 'full' if arm=='full-verifier' else 'none','pass':result['visible_pass'] if arm=='partial-verifier' else result['full_pass'],'violations':errors if arm in ARMS[3:] else []}
        usage=completion['response'].get('usage',{})
        attempts.append(dict(attempt=index,output=output,raw_output=completion['output'],effective_answer=answer,accepted_ok=accepted,grade=result,checker=checker,
            prompt_tokens=usage.get('prompt_tokens',0),completion_tokens=usage.get('completion_tokens',0),seconds=completion['latency_s'],cache_hit=completion['cache_hit'],cache_key=completion['key'],finish_reason=completion['response']['choices'][0].get('finish_reason')))
        if accepted or (arm=='partial-verifier' and result['visible_pass']) or (arm=='full-verifier' and result['full_pass']): break
        messages.append({'role':'assistant','content':output})
        feedback = ('Check your previous JSON against every original constraint. Reply exactly OK if all are satisfied; otherwise produce a corrected JSON object only. Do not explain.' if arm=='self-critique' else 'Checker violations:\n'+'\n'.join(errors)+'\nCorrect the JSON. Follow all original constraints. Return only JSON.')
        messages.append({'role':'user','content':feedback})
    return dict(task=task['id'],arm=arm,attempts=len(attempts),final_answer=answer,**grade(task,answer),
        total_prompt_tokens=sum(a['prompt_tokens'] for a in attempts),total_completion_tokens=sum(a['completion_tokens'] for a in attempts),seconds=sum(a['seconds'] for a in attempts),history=attempts)


def import_existing_cache(client):
    """Read only; reuse exact matching requests without modifying existing artifacts."""
    for source in sorted((Path(HARNESS_ROOT)/'results').glob('cache*.jsonl')):
        with source.open() as stream:
            for line in stream:
                try: item=json.loads(line)
                except ValueError: continue # a concurrently written tail is not ours to repair
                req=item.get('request',{})
                if req.get('base_url')==client.base_url and req.get('model')==client.model and item.get('key')==fingerprint(req):
                    client.entries.setdefault(item['key'],item)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--limit',type=int)
    p.add_argument('--models',nargs='+',choices=DEFAULT_BACKENDS,default=['cheap','strong'])
    args=p.parse_args()
    if args.limit is not None and not 1<=args.limit<=40: p.error('--limit must be 1..40')
    selected=tasks()[:args.limit]
    label=f'smoke-{args.limit}' if args.limit else 'full'
    directory=ROOT/'runs'/label
    directory.mkdir(parents=True,exist_ok=True)
    for model in ('cheap','strong'):
        if model not in args.models: continue
        params=dict(temperature=0,seed=20261109,max_tokens=500)
        if model=='cheap': params['chat_template_kwargs']={'enable_thinking':False}
        config=dict(version=1,model=model,tasks_hash=fingerprint(selected),params=params,arms=ARMS)
        manifest_path=directory/f'{model}-manifest.json'
        if manifest_path.exists() and json.loads(manifest_path.read_text())['config']!=json.loads(json.dumps(config)):
            raise ValueError('Run configuration changed; use a fresh runs directory')
        manifest=dict(config=config,complete=False,smoke=bool(args.limit),expected_rows=len(selected)*5,started_at=datetime.now(timezone.utc).isoformat())
        write_json(manifest_path,manifest)
        # 1+2+4+8+16+32+64+128 = 255s would exceed spec; seven retries waits 127s.
        client=ModelClient(**DEFAULT_BACKENDS[model],cache=ROOT/'results'/f'cache-{model}.jsonl',timeout=300,retries=7)
        import_existing_cache(client)
        rows=[]
        for task in selected:
            for arm in ARMS:
                row=dict(model=model,**run_arm(task,arm,client,params))
                rows.append(row)
                write_json(directory/f'{model}.json',rows)
                print(f'{model} {task["id"]} {arm}: full={row["full_pass"]} attempts={row["attempts"]}',flush=True)
        manifest['complete']=True
        write_json(manifest_path,manifest)
    print(directory)
if __name__=='__main__': main()
