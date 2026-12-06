import json
import sys
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent
HARNESS_ROOT = os.environ.get('EVAL_HARNESS_DIR')
if not HARNESS_ROOT:
    raise SystemExit('Set EVAL_HARNESS_DIR to the local eval-harness directory (including harness/ and tasks/suite.jsonl).')
sys.path.append(HARNESS_ROOT)
from harness.client import ModelClient, DEFAULT_BACKENDS, fingerprint
from harness.tasks import load_tasks, build_messages
from harness.verifiers import verify_digest, strip_thinking
from harness.stats import wilson
ARMS = ('plain', 'designed-prompt', 'self-critique', 'partial-verifier', 'full-verifier')
VISIBLE = {'valid_json', 'exact_keys', 'title_string', 'title_length', 'bullet_strings', 'bullet_count', 'word_limit'}

def tasks():
    old = [t for t in load_tasks() if t['category'] == 'digest']
    new = load_tasks(ROOT / 'tasks/new_digest.jsonl')
    # Interleave to exercise both sources in a two-task smoke test.
    return [t for pair in zip(old, new) for t in pair]

def grade(task, answer):
    result = verify_digest(task, answer)
    checks = {k: bool(v) for k, v in result['checks'].items()}
    return dict(full_pass=all(checks.values()), visible_pass=all(v for k,v in checks.items() if k in VISIBLE),
                content_pass=all(v for k,v in checks.items() if k not in VISIBLE), score=result['score'], checks=checks)

def violations(task, result, partial=False):
    c = task['constraints']
    descriptions = {'valid_json':'Output must be one strict JSON object, with no duplicate keys or commentary.',
      'exact_keys':'Use exactly the keys title and bullets.', 'title_string':'title must be a nonempty string.',
      'title_length':f'title must have at most {c["title_max_chars"]} characters.',
      'bullet_strings':'bullets must be a nonempty array of nonempty strings.',
      'bullet_count':f'Use exactly {c["bullet_count"]} bullets.',
      'word_limit':f'Each bullet must have at most {c["max_words"]} whitespace-separated words.',
      'title_prefix':f'title must start with {c.get("title_prefix", "")!r}.'}
    messages = []
    for k,v in result['checks'].items():
        if v or (partial and k not in VISIBLE): continue
        if k.startswith('required:'): desc = f'Bullets must contain whole term {k.split(":",1)[1]!r} (case-insensitive).'
        elif k.startswith('forbidden:'): desc = f'Title and bullets must not contain whole term {k.split(":",1)[1]!r} (case-insensitive).'
        elif k.startswith('position:'):
            _, pos, term = k.split(':',2)
            desc = f'Bullet {pos} must contain whole term {term!r} (case-insensitive).'
        else: desc = descriptions[k]
        messages.append(k + ': ' + desc)
    return messages

def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, indent=2) + '\n')
    tmp.replace(path)
