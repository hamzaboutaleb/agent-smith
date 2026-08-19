# Benchmark report

This report compares LLMs on SWE-bench tasks, all with our own agent. The moulinette graded every patch.
The `solution.json` file of each run is in [`benchmark/`](benchmark), in one folder per task.

## 1. Setup

### Models

| Model | Provider | Reasoning effort |
|---|---|---|
| `qwen/qwen3.8-27b` | Groq | none |
| `openai/gpt-oss-120b` | Groq | low |
| `openai/gpt-oss-20b` | Groq | low |
| `nvidia/nemotron-3.5-super-vl:free` | OpenRouter | none |

Both providers have a free tier. The rest of this report uses the short model names.

### Tasks

| Task | Project |
|---|---|
| `sympy__sympy-14711` | SymPy |
| `scikit-learn__scikit-learn-13439` | scikit-learn |
| `django__django-11066` | Django |

These three tasks belong to the exam and come from three different projects, so a model cannot do well
by knowing only one code base. The two strongest models also ran on the other three exam tasks.

### Limits of this comparison

- **Four models instead of five, and one missing run.** nemotron did not run on Django.
- **Few runs.** Most combinations ran once. The same model can pass and fail the same task, so a
  single result is weak evidence.
- **The agent changed between runs.** The version column in the results shows which runs are comparable.
- **Known bugs.** SWE-bench is public, so a model may know a fix from its training data.

| Version | Change |
|---|---|
| A | first version that could finish a SWE-bench task |
| B | asks the LLM to start with the tests, and shows only the test output |
| C | waits as long as the provider asks, and tries every API key first |
| D | tells the LLM how to finish when its reply has no code |
| E | refuses a final answer that is not a git patch |

## 2. Results

A run may use 30 iterations, 300,000 input tokens, 10,000 output tokens and 900 seconds.
No run broke these limits.

### The three compared tasks

| Task | Model | Run | Version | Result | Iterations | Input tokens | Output tokens | Time |
|---|---|---|---|---|---|---|---|---|
| sympy-14711 | qwen3.8-27b | 1 | B | **Pass** | 5 | 11,271 | 370 | 20 s |
| sympy-14711 | gpt-oss-120b | 1 | D | Fail: empty patch | 7 | 19,046 | 1,372 | 94 s |
| sympy-14711 | gpt-oss-120b | 2 | D | **Pass** | 5 | 11,934 | 1,160 | 11 s |
| sympy-14711 | gpt-oss-20b | 1 | D | Fail: error 400 | 0 | 0 | 0 | 1 s |
| sympy-14711 | nemotron-3.5-super-vl | 1 | A | **Pass** | 28 | 193,594 | 3,618 | 89 s |
| sympy-14711 | nemotron-3.5-super-vl | 2 | B | Fail: daily limit | 0 | 0 | 0 | 65 s |
| scikit-learn-13439 | qwen3.8-27b | 1 | B | **Pass** | 9 | 31,338 | 372 | 224 s |
| scikit-learn-13439 | gpt-oss-120b | 1 | C | Fail: error 413 | 17 | 56,105 | 3,306 | 349 s |
| scikit-learn-13439 | gpt-oss-120b | 2 | D | Fail: error 400 | 0 | 0 | 0 | 1 s |
| scikit-learn-13439 | gpt-oss-120b | 3 | D | **Pass** | 7 | 16,956 | 2,150 | 54 s |
| scikit-learn-13439 | gpt-oss-20b | 1 | C | Fail: error 400 | 0 | 0 | 0 | 169 s |
| scikit-learn-13439 | nemotron-3.5-super-vl | 1 | D | Fail: no answer | 30 | 275,112 | 3,452 | 97 s |
| django-11066 | qwen3.8-27b | 1 | D | **Pass** | 4 | 13,929 | 190 | 94 s |
| django-11066 | gpt-oss-120b | 1 | D | **Pass** | 4 | 9,684 | 381 | 10 s |
| django-11066 | gpt-oss-20b | 1 | D | Fail: error 400 | 0 | 0 | 0 | 1 s |
| django-11066 | nemotron-3.5-super-vl | – | – | not run | – | – | – | – |

- **Error 400**: "Tool choice is none, but model called a tool". The model tried to use the tool format
  of the provider instead of writing a code block, and Groq rejected the reply.
- **Error 413**: the conversation had grown to 8,022 tokens, and Groq allows 8,000 per minute.
- **Daily limit**: OpenRouter allows 50 free requests per day. This run says nothing about the model.

### The other exam tasks

| Task | Model | Run | Version | Result | Iterations | Input tokens | Output tokens | Time |
|---|---|---|---|---|---|---|---|---|
| sympy-18189 | qwen3.8-27b | 1 | D | **Pass** | 4 | 10,420 | 235 | 52 s |
| sympy-18189 | gpt-oss-120b | 1 | D | **Pass** | 5 | 11,636 | 1,194 | 52 s |
| sympy-13480 | qwen3.8-27b | 1 | D | Fail: answer was a sentence | 7 | 19,884 | 400 | 139 s |
| sympy-13480 | qwen3.8-27b | 2 | E | **Pass** | 6 | 15,136 | 299 | 77 s |
| sympy-13480 | gpt-oss-120b | 1 | D | Fail: empty patch | 4 | 5,428 | 509 | 37 s |
| sympy-13480 | gpt-oss-120b | 2 | E | **Pass** | 4 | 8,111 | 447 | 22 s |
| xarray-4629 | qwen3.8-27b | 1 | E | **Pass** | 6 | 21,162 | 253 | 130 s |
| xarray-4629 | gpt-oss-120b | 1 | E | **Pass** | 11 | 36,794 | 2,844 | 170 s |

The second runs on sympy-13480 do not show that version E helped: both models handed in a valid patch
at the first try, so the new check had nothing to refuse.

## 3. Provider reliability

These numbers cover all 23 runs. One step needs one reply from the LLM, and each retry is one more request.

| Model | Provider | Response time | Time per step with waiting | Retries | Steps that needed a retry | Availability |
|---|---|---|---|---|---|---|
| qwen3.8-27b | Groq | 1.3 s | 13.7 s | 37 | 19 of 41 | 41 of 41 (100%) |
| gpt-oss-120b | Groq | 0.9 s | 7.3 s | 26 | 19 of 64 | 64 of 66 (97%) |
| gpt-oss-20b | Groq | – | – | – | – | 0 of 3 (0%) |
| nemotron-3.5-super-vl | OpenRouter | 2.8 s | 2.8 s | 0 | 0 of 58 | 58 of 59 (98%) |

- **Response time** is the average over the steps that needed no retry, so it contains no waiting.
- **Availability** is the share of steps that got a reply in the end, after retries if needed.
- Retries of a step that never got a reply are not saved in `solution.json`, so they are not counted here.

What this means:

- **Groq answers fast, but its limit per minute slows the agent down.** It allows 8,000 tokens per minute
  for each model. A step with qwen took ten times longer with waiting than a reply without it.
- **OpenRouter was slower per reply, but none of its 58 replies needed a retry.** Its limit is 50 free
  requests per day. One nemotron run used 30 of them, and another run got no reply because none were left.
- **gpt-oss-20b was not usable with our agent.** All three runs ended with error 400 at the first step.
  The same error stopped one run of gpt-oss-120b.

## 4. Intermediary metrics

We read these values from the steps in the `solution.json` files. Three runs of gpt-oss-20b, one of
gpt-oss-120b and one of nemotron are missing, because they ended before their first step.

- **First read** and **first edit**: the first step that opens or changes the file that has to be
  repaired. An edit that fails does not count.
- **Tests pass**: the first step in which all tests pass.
- **Steps after pass**: the steps between that step and `final_answer`. Zero is ideal.

| Task | Model | Run | First read | First edit | Tests pass | Final answer | Steps after pass |
|---|---|---|---|---|---|---|---|
| sympy-14711 | qwen3.8-27b | 1 | 2 | 4 | 4 | 5 | 0 |
| scikit-learn-13439 | qwen3.8-27b | 1 | 4 | 7 | 8 | 9 | 0 |
| django-11066 | qwen3.8-27b | 1 | 2 | 3 | 3 | 4 | 0 |
| sympy-18189 | qwen3.8-27b | 1 | 2 | 3 | 3 | 4 | 0 |
| sympy-13480 | qwen3.8-27b | 1 | 2 | 3 | 3 | 7 | 3 |
| sympy-13480 | qwen3.8-27b | 2 | 2 | 5 | 5 | 6 | 0 |
| xarray-4629 | qwen3.8-27b | 1 | 3 | 4 | 5 | 6 | 0 |
| sympy-14711 | gpt-oss-120b | 1 | 4 | never | never | 7 | – |
| sympy-14711 | gpt-oss-120b | 2 | never | 3 | 3 | 5 | 1 |
| scikit-learn-13439 | gpt-oss-120b | 1 | 11 | 10 | 12 | never | – |
| scikit-learn-13439 | gpt-oss-120b | 3 | 5 | 4 | 6 | 7 | 0 |
| django-11066 | gpt-oss-120b | 1 | never | 3 | 3 | 4 | 0 |
| sympy-18189 | gpt-oss-120b | 1 | never | 4 | 4 | 5 | 0 |
| sympy-13480 | gpt-oss-120b | 1 | never | never | never | 4 | – |
| sympy-13480 | gpt-oss-120b | 2 | never | 3 | 3 | 4 | 0 |
| xarray-4629 | gpt-oss-120b | 1 | 6 | 1 | 9 | 11 | 1 |
| sympy-14711 | nemotron-3.5-super-vl | 1 | 1 | 7 | 26 | 28 | 1 |
| scikit-learn-13439 | nemotron-3.5-super-vl | 1 | 7 | 17 | never | never | – |

What this means:

- **qwen works in the right order.** It ran the tests first, read the file, and only then edited it, in
  all seven runs. Six runs handed in the answer directly after the tests passed.
- **gpt-oss-120b edits without looking.** In all seven runs with an edit, it had not read the file
  before. This is fast when the guess is right. On scikit-learn, its first edit broke the file in both runs.
- **gpt-oss-120b often sends no code.** This happened in 21 of its 64 steps, and in none of the 41
  steps of qwen. Each of these steps costs a request without any progress.
- **nemotron explores for too long.** On scikit-learn it needed 17 steps for its first edit, never ran
  the tests, and used all 30 steps.

## 5. Ablation study

**Problem.** On scikit-learn, gpt-oss-120b repaired the bug and all tests passed at step 12. It then
wrote that all tests pass, but without any code, at steps 13 and 16. The agent only answered that it found
no code. The model never called `final_answer`, and the conversation grew until Groq refused it.

**Change.** Between versions C and D we added one sentence to the answer of the agent. Nothing else in
the agent changed.

```
  No code was found in your reply. Write it between ```python and ```.
+ If the task is done, call final_answer() in such a code block.
```

**Same task, same model** (scikit-learn-13439, gpt-oss-120b):

| Run | Version | Result | Iterations | Input tokens | Output tokens | Time |
|---|---|---|---|---|---|---|
| 1 | C (before) | Fail: error 413 | 17 | 56,105 | 3,306 | 349 s |
| 2 | D (after) | Fail: error 400 | 0 | 0 | 0 | 1 s |
| 3 | D (after) | **Pass** | 7 | 16,956 | 2,150 | 54 s |

**These runs alone do not prove that the change helped.** Run 2 failed before the agent could do
anything. In run 3 the model called `final_answer` directly after the tests passed, so it did not need
the new sentence at that point.

**The next step after such a reply shows more.** We looked at every reply of gpt-oss-120b
that had no code although the tests had already passed:

| Version | Task | Step | Reply without code | Next step |
|---|---|---|---|---|
| C (before) | scikit-learn-13439 | 13 | said that the tests pass | wrote a diff as Python code |
| C (before) | scikit-learn-13439 | 16 | said that the tests pass | copied the class as Python code |
| D (after) | sympy-14711, run 2 | 4 | `final_answer(...)` without a code block | called `final_answer` |
| E (after) | xarray-4629 | 10 | said that the tests pass | called `final_answer` |

Before the change, the model finished in 0 of 2 cases. After it, in 2 of 2. But on sympy-14711 it already
wanted to finish, so the old answer might have been enough there. The clearest case is xarray-4629. The
numbers are small and the tasks differ, so this is a sign and not a proof. We kept the change, because
it costs one sentence.

**Possible side effect.** The sentence may also invite the model to finish too early. On sympy-14711,
run 1, it sent two replies without code and then handed in an empty patch. Version E now refuses such
an answer.

## 6. Conclusions

| Model | Tasks solved | Runs passed | Average input tokens per run | Decision |
|---|---|---|---|---|
| qwen3.8-27b | 6 of 6 | 6 of 7 | 17,591 | **selected** |
| gpt-oss-120b | 6 of 6 | 6 of 10 | 19,522 | second choice |
| nemotron-3.5-super-vl | 1 of 2 | 1 of 3 | 234,353 | disregarded |
| gpt-oss-20b | 0 of 3 | 0 of 3 | – | disregarded |

A task counts as solved if at least one run passed. The average leaves out runs without any step.

- **We selected qwen3.8-27b.** It passed the most runs, always sent code, and read the file before each
  first edit. Its only failure was a correct repair with a sentence as the answer, and the agent now
  refuses such an answer. Its weak point is time: 19 of its 41 steps had to wait for the limit of Groq.
- **gpt-oss-120b is the second choice.** It also solved every task, and often in less time. But it
  failed in four of ten runs, for three different reasons: an empty patch, error 400 and error 413.
  The user can choose it with `--model-name`; the agent does not switch by itself.
- **nemotron-3.5-super-vl can be disregarded.** It used about 13 times more input tokens than qwen. Two
  such runs use up the 50 free requests of a day. Its successful run used an older agent, so a new run
  could need fewer steps.
- **gpt-oss-20b can be disregarded.** It never completed a single step with our agent.

**What is still open.** A fifth model and the Django run of nemotron are missing. More runs per model
would show how much of the difference between qwen and gpt-oss-120b is chance.
