import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from run import run_arm
from tasks.build_tasks import build

class FakeClient:
    def __init__(self, outputs): self.outputs=iter(outputs); self.messages=[]
    def complete(self,messages,params):
        self.messages.append(json.loads(json.dumps(messages)))
        output=next(self.outputs)
        return dict(output=output,response={'usage':{'prompt_tokens':10,'completion_tokens':5},'choices':[{'finish_reason':'stop'}]},latency_s=1,cache_hit=False,key='test')

class Tests(unittest.TestCase):
    def test_references(self):
        suite=tasks()
        self.assertEqual(len(suite),40); self.assertEqual(len({t['id'] for t in suite}),40)
        self.assertEqual(build(),load_tasks(ROOT/'tasks/new_digest.jsonl'))
        for t in suite:
            with self.subTest(task=t['id']): self.assertTrue(grade(t,t['reference'])['full_pass'])
    def test_strict_json(self):
        for answer in ('{"title":"a","title":"b","bullets":[]}', '{"title":NaN,"bullets":[]}', '```json\n{}\n```'):
            self.assertFalse(grade(tasks()[0],answer)['visible_pass'])
    def test_hidden_failure_partial_stops(self):
        t=tasks()[0]; obj=json.loads(t['reference']); obj['bullets']=['Nothing happened.','Nothing changed.']; bad=json.dumps(obj)
        client=FakeClient([bad]); row=run_arm(t,'partial-verifier',client,{})
        self.assertEqual(row['attempts'],1); self.assertTrue(row['visible_pass']); self.assertFalse(row['content_pass'])
        self.assertEqual(row['history'][0]['checker']['violations'],[])
        client=FakeClient([bad,t['reference']]); row=run_arm(t,'full-verifier',client,{})
        self.assertEqual(row['attempts'],2); self.assertTrue(row['full_pass'])
        self.assertIn('required:Aster',client.messages[1][-1]['content'])
    def test_self_ok_preserves_answer(self):
        t=tasks()[0]; client=FakeClient([t['reference'],'OK'])
        row=run_arm(t,'self-critique',client,{})
        self.assertEqual(row['attempts'],2); self.assertEqual(row['final_answer'],t['reference'])
        self.assertEqual(row['total_prompt_tokens'],20)
        self.assertNotIn('Checker violations',client.messages[1][-1]['content'])
    def test_cap_and_last_answer(self):
        t=tasks()[0]
        for arm in ARMS[2:]:
            row=run_arm(t,arm,FakeClient(['bad','worse','last']),{})
            self.assertEqual(row['attempts'],3); self.assertEqual(row['final_answer'],'last')
    def test_prefix_hidden(self):
        t=next(t for t in tasks() if 'title_prefix' in t['constraints'])
        obj=json.loads(t['reference']); obj['title']='Wrong'; r=grade(t,json.dumps(obj))
        self.assertTrue(r['visible_pass']); self.assertFalse(r['content_pass'])
        self.assertEqual(violations(t,r,True),[])
    def test_reference_not_in_prompt(self):
        for t in tasks(): self.assertNotIn(t['reference'],str(build_messages(t)))

if __name__=='__main__': unittest.main()
