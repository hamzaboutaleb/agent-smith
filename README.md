*This project has been created as part of the 42 curriculum by hboutale.*

# Agent Smith

## Description

Agent Smith is an autonomous agent that solves coding tasks. A Large Language Model (LLM) writes
Python code, a sandbox runs it, and the LLM uses the output to decide what to do next.

It works on two benchmarks:

| Benchmark | Task | Result |
|---|---|---|
| MBPP | write one small Python function | the source code of the function |
| SWE-bench | repair a bug in a real project | a git patch |

The agent loop, the sandbox and the tools are written from scratch, without an agent framework.

## Instructions

### Installation

You need Linux and [uv](https://docs.astral.sh/uv/). SWE-bench also needs Docker.

```bash
uv sync
```

Create a file named `.env` with the API keys of your LLM services. Separate several keys with commas:

```
GROQ_API_KEY=first_key,second_key
OPENROUTER_API_KEY=your_key
```

The name comes from the address of the service: `https://api.groq.com/openai/v1` uses
`GROQ_API_KEY`. If that variable is not set, the agent uses `LLM_API_KEY`. Any service with an
OpenAI-compatible API works.

### Solve an MBPP task

Save this as `task.json`:

```json
{
  "task_id": 2,
  "task_definition": "Write a function to check whether a number is even.",
  "function_definition": "def is_even(number):",
  "test_list": ["assert is_even(4) == True", "assert is_even(7) == False"]
}
```

```bash
uv run --env-file .env python -m agent_mbpp \
    --task-file task.json --output solution.json \
    --model-name "qwen/qwen3.8-27b" \
    --provider-url "https://api.groq.com/openai/v1" \
    --reasoning-effort none
```

### Solve a SWE-bench task

The task file contains `instance_id`, `problem_statement`, `docker_image`, `eval_script`,
`hints_text` and `repo`. The moulinette of the project can export one. Download the image named in
`docker_image` first. It needs several GB.

```bash
docker pull <docker_image>
uv run --env-file .env python -m agent_swebench \
    --task-file task.json --output solution.json \
    --model-name "qwen/qwen3.8-27b" \
    --provider-url "https://api.groq.com/openai/v1" \
    --reasoning-effort none
```

### Options of both agents

| Option | Meaning |
|---|---|
| `--max-iterations` | how many steps the agent may use (default: 10 for MBPP, 30 for SWE-bench) |
| `--reasoning-effort` | how much the LLM thinks first; not every model accepts every value |
| `--debug` | show every step in the terminal |

The output file contains the answer, every step, the tokens, the retries and the times.

### Use only the sandbox

```bash
uv run sandbox                                          # a Python prompt
uv run sandbox sandbox_template.json                    # with your own rules
uv run sandbox --mcp-stdio "python mcp_tools_mbpp.py"   # with the tools of an MCP server
```

### Run the tests

```bash
uv run pytest
```

## System architecture

```
 LLM service  <-->  agent loop  <-->  sandbox  <-->  worker process (runs the code)
                                         |
                                         v
                                     MCP client  <-->  tool server  <-->  Docker container
                                                                          (SWE-bench only)
```

| Part | Responsibility |
|---|---|
| `src/agent/` | agent loop, LLM access, prompts, solution file |
| `src/agent_mbpp/` | MBPP task format, prompt and command |
| `src/agent_swebench/` | SWE-bench task format, prompt, container and command |
| `src/sandbox/` | runs untrusted code, and connects it to the tools |
| `mcp_tools_mbpp.py`, `mcp_tools_swebench.py` | tool servers; they do not depend on the agent |

The agent loop knows only an `LLM` interface with one method, `complete`. Three classes implement it:

- `ChatCompletionsLLM` sends one request to the service.
- `RotatingLLM` tries the next API key when a limit is reached.
- `RetryingLLM` waits when no key is free, as long as the service asks with `Retry-After`.

## Agent loop

1. The LLM receives the rules, the description of the sandbox and its tools, and the task.
2. It answers with a **thought** and one Python **code** block.
3. The sandbox runs the code. Variables stay available in later steps.
4. The LLM receives the output, or the error, as an **observation**.
5. The loop ends when the code calls `final_answer()`, or after the last allowed step.

An answer without code gets an explanation of the expected format. If the last line of the code is
an expression, its value is printed. If the LLM service fails for good, the finished steps are still
saved, together with the error.

## Sandbox design

The code runs in a separate process. Everything that the configuration does not list is blocked:
imports, folders, execution time, memory and output size. The protection has several layers:

1. **Code check:** the syntax tree is checked before the code runs, for example for access to
   internal attributes such as `__class__`.
2. **Restricted Python:** only safe built-in functions and authorized modules are available, and
   dangerous parts of these modules are hidden.
3. **Audit hook:** Python reports sensitive actions, such as opening a file, and the sandbox can
   refuse them.
4. **Landlock:** the Linux kernel itself blocks other files and programs and, if it is recent enough,
   TCP connections and signals to other processes.
5. **Separate process:** it is stopped when it exceeds the time limit.

**Known limits:** Python itself cannot be locked completely, so some tricks can get past layers 1 to 3.
Landlock is the layer that contains them. On a kernel without Landlock, the sandbox prints a warning
and continues without layer 4. UDP is blocked only by layer 3.

## Tools

The tools are [MCP](https://modelcontextprotocol.io) servers. The sandbox turns each tool into a
Python function, so the LLM calls it like any other function. Tools run outside the sandbox.

**MBPP:** `run_tests` runs the solution against a list of tests.

**SWE-bench:** the tools work inside the container of the task.

| Tool | Purpose |
|---|---|
| `read_file` | read lines of a file, with line numbers |
| `edit_file` | replace a text that occurs exactly once; warns about a new syntax error |
| `list_files` | list the files in a folder |
| `search_code` | search for a regular expression |
| `search_function_or_class_definition_in_code` | find where a name is defined |
| `find_references` | find where a name is used, with jedi |
| `run_command` | run a shell command, for at most 120 seconds |
| `run_tests` | run the evaluation script, and return only the output of the tests |
| `get_patch` | return all changes as a git patch |

## Benchmark results and analysis

First results, graded by the moulinette of the project:

| Task | Model | Result | Steps | Input tokens | Output tokens | Time |
|---|---|---|---|---|---|---|
| sympy__sympy-14711 | nemotron-3.5-super-vl | passed | 25 | 184,518 | 4,459 | 123 s |
| sympy__sympy-14711 | nemotron-3.5-super-vl | passed | 28 | 193,594 | 3,618 | 89 s |
| sympy__sympy-14711 | qwen3.8-27b | passed | 5 | 11,271 | 370 | 20 s |
| scikit-learn__scikit-learn-13439 | qwen3.8-27b | passed | 9 | 31,338 | 372 | 224 s |

- The agent was improved between these runs. The last two used a prompt that starts with the tests,
  and a shorter test output. The model changed too, so the table does not show which change helped.
- Most of the 224 seconds were spent waiting for the token limit of the free service.

A comparison of more models will follow in `BENCHMARK_REPORT.md`.

## Resources

- [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629)
- [Executable Code Actions Elicit Better LLM Agents (CodeAct)](https://arxiv.org/abs/2402.01030)
- [SWE-bench: Can Language Models Resolve Real-World GitHub Issues?](https://arxiv.org/abs/2310.06770)
- [SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering](https://arxiv.org/abs/2405.15793)
- [Program Synthesis with Large Language Models (MBPP)](https://arxiv.org/abs/2108.07732)
- [Model Context Protocol](https://modelcontextprotocol.io)
- [Landlock: unprivileged access control](https://docs.kernel.org/userspace-api/landlock.html)
- [Python audit hooks (PEP 578)](https://peps.python.org/pep-0578/)

### How AI was used

An AI coding assistant was used in all parts of the project: to explain the concepts, to propose the
design, to write code, tests and this README, and to analyse the runs of the agent. The work was done
in small steps, and the author approved each step before it was written.
