# A Better Prompt Beat My Verifier Loop Once. Over Three Runs, It Didn't
### I reran 80 constrained digest tasks on Qwen3-4B with three sampled runs. Verifier loops reliably beat the plain prompt; the designed prompt's lead over them did not survive.

In my first version of this experiment, a carefully designed single prompt beat every verifier loop I tested. On 40 strict-JSON digest tasks, Qwen3-4B passed 90% with the designed prompt, 82.5% with a verifier loop, and 67.5% with the plain prompt.

That was one greedy run on 40 tasks, so I reran it. I doubled the task set to 80, kept the temperature-0 run as a reference, and added three sampled runs at temperature 0.7.

Some of the result held and some of it did not:

- **Held:** verifier loops beat the plain prompt, and the effect was clear.
- **Held:** self-critique was a rubber stamp. Across 240 sampled reviews, the model said `OK` every single time, including on the 47 drafts that broke the contract.
- **Did not hold:** the designed prompt's lead over the loops. In the reference run it was still ahead (92.5% vs 88.75%). Across the sampled runs the partial-verifier loop came first (93.3% vs 88.3%), but neither gap is statistically meaningful.
- **Changed:** the token story. On the larger task set, the loops needed fewer revisions and cost about the same as the designed prompt.

![Headline results table](../charts/v2/headline.png)

This is part of a series of hands-on local experiments. I started with an eval harness, built a router, compared judges with deterministic verifiers, and then let the measurement feed back into generation. The experiment was inspired by [Loop Engineering for AI Agents](https://medium.com/@harsz89/loop-engineering-for-ai-agents-stop-writing-prompts-start-designing-loops-0b5e36d83bab) and [Agent = Model + Harness](https://medium.com/@thesobelfilter/agent-model-harness-what-actually-makes-an-llm-useful-b511eb7be619).

## What I tested

Every task was a fictional daily digest that had to come back as one strict JSON object, with a title and bullets plus structural and lexical constraints. One short task, for example, gave fictional wetlands updates and asked for exactly two bullets. The bullets had to include `Marsh`, `Reed`, and `14`, exclude `Glitter`, and stay within 12 words each, under a title of at most 40 characters.

I compared five arms:

- **Plain:** the existing digest prompt, sent once.
- **Designed prompt:** the same task plus a numbered checklist, an instruction to verify each item silently, and a final reminder to output only JSON.
- **Self-critique:** the model reviewed its own draft and either replied exactly `OK` or returned corrected JSON.
- **Partial-verifier loop:** a program checked the visible structure (strict JSON, keys, bullet count, word limits, title length) and sent back the exact failures.
- **Full-verifier loop:** the program checked the whole contract, including required terms, forbidden terms and ordering, and sent back every failure.

Each loop allowed a draft plus up to two revisions. Every final answer was graded on the full contract. The full verifier uses the same checks as the grader, so it is an upper bound rather than a realistic claim about open-ended writing.

## What changed in the rerun

- **Tasks:** 80 instead of 40. I kept the original 40 and added 40 new ones, balanced across three difficulty levels. I checked that every new reference answer passes its own contract.
- **Runs:** one temperature-0 reference run plus three runs at temperature 0.7. The reference run reuses the v1 settings, and on the original 40 tasks it reproduced v1 exactly: plain 67.5%, designed 90%, loops 82.5%, self-critique 67.5%.
- **Model:** Qwen3-4B-Instruct-2507 Q4_K_M only, served by llama.cpp on a shared CPU box. I dropped Qwen3-0.6B from the rerun because it was at the floor in v1: every arm finished at 22.5–25%, and the loops mostly damaged its output by wrapping JSON in Markdown fences. I'm not repeating that result here; see the fence note in the caveats below.
- **Seeds:** each sampled call gets its own seed, derived from the run, task and arm. In an earlier rerun in this series I had used one seed per run, which correlated the first sampled tokens across tasks and produced a misleading run. I fixed that before this experiment started.
- **Statistics:** Wilson intervals per run, task-clustered bootstrap intervals for the pooled sampled results, a per-task sign-flip permutation test on run-averaged outcomes, and exact McNemar tests within each run.

## Results

![Full pass per run](../charts/v2/full-pass-by-run.png)

Pooled over the three sampled runs (80 tasks × 3 runs = 240 task-runs per arm), the headline table above gives full-contract pass rates, bootstrap intervals and the range across runs. Run-to-run spread was 4–9 points per arm, so a single run can easily reorder arms that are this close.

### Verifier loops beat plain. This held.

In the reference run, both verifier loops won 8 tasks against plain and lost none (exact McNemar p=0.0078). Across the sampled runs, the partial-verifier loop was 10.8 points ahead of plain (19 tasks better on average, 4 worse; permutation p=0.002; bootstrap CI +4.6 to +17.5 points). The full-verifier loop was 8.8 points ahead (p=0.009; CI +2.9 to +15.0).

The attempt curves show real repair, not luck. Pooled across sampled runs, the partial-verifier loop went from 81.7% after the first draft to 86.3% after one revision and 93.3% after two.

![Cumulative pass by attempt](../charts/v2/attempts-curve.png)

### The designed prompt still beats plain, but by less

At temperature 0 the designed prompt beat plain on 13 tasks and lost on 2 (p=0.0074). Under sampling, the gap shrank to 5.8 points (18 tasks better, 6 worse; p=0.072; CI 0 to +11.7). It was positive in all three sampled runs, but only significant in one of them on its own.

### Designed prompt vs the loops: no longer a clear winner

This is the conclusion that did not survive. v1 said the designed prompt beat every loop. In this rerun:

- At temperature 0 on 80 tasks, the designed prompt led the loops by 3.75 points (8 wins, 5 losses; p=0.58).
- Across the sampled runs, the partial-verifier loop led the designed prompt by 5 points (p=0.16; CI −0.8 to +11.3), and the full-verifier loop led by 2.9 points (p=0.47).

The honest reading is a tie with a slight edge to the loops under sampling. One extra observation fits that: the designed prompt was the only arm whose content pass dropped noticeably (97.9% pooled, vs 99–100% for the others). It sometimes dropped a required term (5 of 240 task-runs, all on the same two tasks). The loops did not fix this kind of slip; their plain-prompt drafts simply made it less often.

### Cost: roughly a wash now

In v1, the loops averaged 569 tokens per task and the designed prompt 443, so the prompt was both better and cheaper. On the 80-task set, the loops needed fewer revisions, about 1.3 calls per task. Pooled sampled cost was 423 tokens for the partial loop, 431 for the full loop and 426 for the designed prompt. Plain cost 280, and self-critique cost 599 because it always made a second call.

![Cost versus full-contract quality](../charts/v2/cost-vs-quality.png)

### Self-critique was still a rubber stamp

In all 80 reference reviews and all 240 sampled reviews, the model replied `OK` and never revised. Of those drafts, 17 in the reference run and 47 in the sampled runs broke the contract anyway. Self-critique therefore scored like plain, at roughly twice the tokens. Its small differences from plain under sampling (8 tasks better, 11 worse; p=0.50) come from sampling different first drafts, not from any revision.

### Partial vs full verifier: still no real difference

In v1 the two verifier loops produced identical results, because the 4B model's drafts never failed a content constraint. In the reference run of this rerun they were again identical. Under sampling they diverged slightly: partial 93.3%, full 91.3% (5 tasks better for full, 9 for partial; p=0.34). That is noise, not evidence that partial checking is better.

Content pass stayed at about 99–100% for the loops. So I still can't answer the question I cared about: whether a partial checker lets unchecked content rot. This model barely fails content constraints, and the full verifier's extra feedback almost never had anything to say.

![Visible and content pass rates](../charts/v2/visible-vs-content.png)

### What still fails

Most remaining failures were structural. Across sampled runs, the loops' failures were mostly titles that were too long (13 failures for partial, 18 for full), even after two rounds of explicit feedback. Plain failed mostly on title length (28) and word limits (14). The designed prompt halved title-length failures (to 14) and cut word-limit failures to 10.

## Artifacts and caveats

- **The new tasks are easier.** On the 40 new tasks, plain already passed 90% at temperature 0, compared with 67.5% on the original 40. That compresses all the gaps on the combined set. On the original 40, pooled sampled results were: partial verifier 89.2%, full verifier 85.8%, designed 82.5%, plain 74.2%, self-critique 73.3%. The ordering matches the combined set, so the easier tasks don't explain the flip, but they do shrink the effects.
- **v1 was a single greedy run.** Its ranking of designed prompt over the loops matched this rerun's temperature-0 run. It did not match sampled behaviour. A single run at temperature 0 is one draw from one decoding path, not a measure of the method.
- **No fences this time.** No 4B output in any arm or run came back wrapped in Markdown fences, so the v1 fence failure is specific to the 0.6B model.
- **Small, synthetic, one model.** These are my own constrained digest tasks and one small local model. They test exact compliance, not open-ended research, coding, tool use or long-horizon agents.
- **Checker = grader.** The full verifier has perfect access to the definition of success. Real tasks usually have qualities that are hard to verify.
- **Still untested:** the obvious hybrid of the designed prompt followed by a verifier loop.
- **Timing** came from a shared CPU box, so I report tokens rather than seconds.

## What I'd tell myself now

- Run more than one sample before ranking methods. My v1 headline came from a single greedy run, and it was the part that didn't replicate.
- When constraints can be checked by a program, a verifier loop is a dependable improvement over a plain prompt.
- A designed prompt is a strong baseline that costs about the same as a short loop. Measure both before choosing one.
- Don't use self-critique as a stopping rule for this kind of model. It approved every draft.
- Keep visible and content checks separate, so you know when a partial checker is actually being tested.
- Next, test the designed prompt with the loop on top.

## Reproduce it

From the experiment workspace:

```bash
python3 prompt-vs-verifier-loop/tasks/build_tasks_v2.py
python3 prompt-vs-verifier-loop/run_v2.py --worker 0 --workers 3   # also run workers 1 and 2
python3 prompt-vs-verifier-loop/analyze_v2.py
```

The v1 results and charts are still in `results/full` and `charts/full`. The v2 outputs are in `results/v2` and `charts/v2`.

---
*Editor notes (remove before publishing): Alternative titles: "My Prompt-vs-Loop Result Didn't Survive Three Samples"; "Verifier Loops Held Up. My Prompt's Lead Didn't." v1 0.6B fence chart is ../charts/full/keep-best-and-fences.png if you want it back.*
