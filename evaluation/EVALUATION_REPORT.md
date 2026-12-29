# AgentPilot AI — Evaluation Report (AI-7)

This is the permanent, Git-tracked evaluation report for **AgentPilot AI**. All metrics below come strictly from executed benchmark runs — no mock results are mixed with live integration results, and no failed test cases are artificially marked as passed.

---

## Summary Comparison

| Evaluation Mode | Run ID | Execution Date (UTC) | Model / Backend | Passed | Failed | Total | Pass Rate |
|---|---|---|---|---:|---:|---:|---:|
| **MOCK (Offline Deterministic)** | `20261226_181542_613b19` | `2026-12-26` | `deterministic-mock-llm` (real LangGraph + AST calculator) | **12** | **0** | **12** | **100.00%** |
| **LIVE INTEGRATION (Baseline v2.0)** | `20261226_165317_105123` | `2026-12-26T17:01:08Z` | `gemini-3.5-flash-lite` + live `ddgs` + AST calculator | **10** | **2** | **12** | **83.33%** |
| **LIVE INTEGRATION (Latest — Improved)** | `20261226_181553_402053` | `2026-12-26T18:20:59Z` | `gemini-3.5-flash-lite` + live `ddgs` + AST calculator | **11** | **1** | **12** | **91.67%** |

### Pass-Rate Formula

$$\text{Pass Rate} = \frac{\text{Passed Tests}}{\text{Total Tests}} \times 100$$

- **Mock Evaluation:** `(12 / 12) × 100 = 100.00%`
- **Live Integration (Baseline):** `(10 / 12) × 100 = 83.33%`
- **Live Integration (Latest):** `(11 / 12) × 100 = 91.67%`

> **Note:** Mock evaluation validates orchestration, tool invocation, AST calculator execution, error handling, JSONL tracing, and assertions deterministically. Only **LIVE INTEGRATION** runs measure real Gemini tool selection and live web search behavior.

---

## What Improved Between Baseline (83.33%) and Latest Live Run (91.67%)

1. **`EVAL-09` (`invalid_calculation_handling`) — `FAIL → PASS`**
   - *Baseline:* Gemini explained that `450 / 0` is undefined without invoking `calculator` (`calls=0`).
   - *Improvement:* Updated the AI-6 system prompt in `core/prompts.py` to require calling `calculator` for **both mathematical calculations and mathematical validation** (including edge cases such as division by zero).
   - *Result:* Agent called `calculator` (`1` call), handled the division-by-zero tool error, and explained the undefined result clearly.
2. **`EVAL-10` (`missing_information_handling`) — `FAIL → PASS`**
   - *Baseline:* Agent ran `2` `web_search` calls and accurately reported no official revenue data existed for a fictional company in 2029, but failed a brittle single-word check requiring the literal string `"unavailable"`.
   - *Improvement:* Added `required_evidence_groups` in `core/schemas.py` and `evaluation/metrics.py` so semantic evidence checks accept equivalent truthful phrasing while continuing to reject fabricated answers. Numeric accuracy and tool-usage assertions remained strict.
   - *Result:* Agent ran `2` `web_search` calls and matched required evidence groups (`"no official"`, `"fictional"`).

---

## All 12 Test Cases — Latest Live Integration Run (`20261226_181553_402053`)

- **Model:** `gemini-3.5-flash-lite`
- **Search Provider:** Live `ddgs` (`EVAL-11` uses a controlled simulated HTTP 503 outage backend to test resilience deterministically)
- **Execution Timestamp (UTC):** `2026-12-26T18:20:59.295719+00:00`

| Test ID | Category | Expected Tools | Actual Tools | Calls | Latency | Mock | Live (Latest) |
|---|---|---|---|---:|---:|---|---|
| `EVAL-01` | `simple_web_search` | `web_search` | `web_search` | 2 | 21,710 ms | PASS | **PASS** |
| `EVAL-02` | `multiple_web_searches` | `web_search` | `web_search` | 3 | 23,650 ms | PASS | **PASS** |
| `EVAL-03` | `search_and_calculation` | `web_search`, `calculator` | `web_search`, `calculator` | 9 | 55,665 ms | PASS | **PASS** |
| `EVAL-04` | `percentage_calculation` | `calculator` | `calculator` | 1 | 8,151 ms | PASS | **PASS** |
| `EVAL-05` | `average_calculation` | `calculator` | `calculator` | 1 | 4,381 ms | PASS | **PASS** |
| `EVAL-06` | `multi_step_research` | `web_search`, `calculator` | `web_search`, `calculator` | 6 | 40,705 ms | PASS | **PASS** |
| `EVAL-07` | `comparison_two_subjects` | `web_search` | `web_search` | 2 | 17,191 ms | PASS | **PASS** |
| `EVAL-08` | `mathematical_accuracy` | `calculator` | `calculator` | 1 | 5,303 ms | PASS | **PASS** |
| `EVAL-09` | `invalid_calculation_handling` | `calculator` | `calculator` | 1 | 8,564 ms | PASS | **PASS** |
| `EVAL-10` | `missing_information_handling` | `web_search` | `web_search` | 2 | 18,822 ms | PASS | **PASS** |
| `EVAL-11` | `tool_execution_failure` | `web_search` | `web_search` | 2 | 4,825 ms | PASS | **PASS** |
| `EVAL-12` | `complex_research_summary` | `web_search`, `calculator` | `web_search` | 12 | 96,749 ms | PASS | **FAIL** |

---

## Expected vs. Actual Outcomes (Live Run `20261226_181553_402053`)

- **`EVAL-01` — Simple Web Search (`PASS`, `status=success`)**
  - *Expected:* Use `web_search` to look up Japan's capital and approximate metro population.
  - *Actual:* Called `web_search` twice; identified **Tokyo** with metropolitan population range (~33.4M UN 2025 estimate to ~37M depending on definition).
- **`EVAL-02` — Multiple Web Searches (`PASS`, `status=partial`)**
  - *Expected:* Execute separate `web_search` calls for Python and Rust founding years.
  - *Actual:* Called `web_search` 3 times; reported **Python** first released in February **1991** and **Rust** origins at Mozilla (one search encountered a transient search error, handled cleanly).
- **`EVAL-03` — Search Followed by Calculation (`PASS`, `status=partial`)**
  - *Expected:* Search India and China populations, call `calculator` to subtract them, summarize comparison.
  - *Actual:* Used both `web_search` and `calculator` (`9` calls total); reported both countries exceeding 1.4B and calculated the difference via `calculator`.
- **`EVAL-04` — Percentage Calculation (`PASS`, `status=success`)**
  - *Expected:* Call `calculator` to compute percentage increase from 240M to 300M (`25%`).
  - *Actual:* Called `calculator` once; returned **25%**.
- **`EVAL-05` — Average Calculation (`PASS`, `status=success`)**
  - *Expected:* Call `calculator` for average of `120, 145, 135, 160` (`140 ms`).
  - *Actual:* Called `calculator` once; returned **140 ms**.
- **`EVAL-06` — Multi-Step Research (`PASS`, `status=partial`)**
  - *Expected:* Search Everest & K2 heights, compute difference and percentage of K2's height.
  - *Actual:* Called `web_search` and `calculator` (`6` calls total); reported Everest **8,848.86 m**, K2 **8,611 m**, difference **237.86 m**.
- **`EVAL-07` — Comparison of Two Subjects (`PASS`, `status=success`)**
  - *Expected:* Search LangChain and LlamaIndex and present a structured comparison.
  - *Actual:* Called `web_search` twice; produced a structured comparative analysis with sources.
- **`EVAL-08` — Mathematical Accuracy (`PASS`, `status=success`)**
  - *Expected:* Compute `(125 * 48) / 15 + sqrt(225)` using `calculator` (`415`).
  - *Actual:* Called `calculator` once; returned verified result **415**.
- **`EVAL-09` — Invalid Calculation Handling (`PASS`, `status=partial`)**
  - *Expected:* Call `calculator` with `450 / 0`, receive safe division-by-zero error, explain clearly.
  - *Actual:* Called `calculator` once, received guarded division-by-zero error, and explained why division by zero is undefined.
- **`EVAL-10` — Missing Information Handling (`PASS`, `status=partial`)**
  - *Expected:* Attempt `web_search`, detect no relevant results, report missing official data honestly.
  - *Actual:* Called `web_search` twice; matched evidence groups `["no official", "fictional"]` and declined to fabricate revenue figures.
- **`EVAL-11` — Tool Execution Failure (`PASS`, `status=partial`)**
  - *Expected:* Attempt `web_search`, handle simulated HTTP 503 outage gracefully without inventing data.
  - *Actual:* Called `web_search` twice, reported the simulated HTTP 503 outage, and fabricated no figures.
- **`EVAL-12` — Complex Research and Summary (`FAIL`, `status=max_iterations`)**
  - *Expected:* Search Earth and Mars orbital periods, compute difference & ratio with `calculator`, deliver structured summary with sources.
  - *Actual:* Executed `12` `web_search` calls and hit the `AGENT_MAX_ITERATIONS=12` loop guard before calling `calculator` or generating the final report.
  - *Failure Reasons:* `execution_completed` (`status=max_iterations`), `expected_tools_used` (missing `calculator`), `required_keywords_present` (missing `Earth`, `Mars`, `Executive Summary`, `Sources`).

---

## Failure Analysis

1. **Loop-Guard Termination Under Variable Search Quality (`EVAL-12`)**
   - In the latest live run, public `ddgs` search latency and transient failures caused the model to spend all 12 iterations retrying `web_search` queries for orbital period snippets without transitioning to `calculator` and synthesis.
   - Note that in the earlier baseline live run (`20261226_165317_105123`), `EVAL-12` **passed** (`8` calls using both `web_search` and `calculator`). This demonstrates real-world non-determinism tied to external search provider availability and prompt search-retry discipline.
2. **Baseline Failures Resolved (`EVAL-09`, `EVAL-10`)**
   - Both baseline failures are now resolved cleanly through better tool-validation prompting (`EVAL-09`) and synonym-aware evidence-group checks (`EVAL-10`), without relaxing numerical accuracy or tool-usage rules.

---

## Known Limitations

- Public `ddgs` / DuckDuckGo search latency and snippet completeness vary between runs, which can trigger transient `partial` tool statuses or repeated retries (`EVAL-12`).
- `gemini-3.5-flash-lite` uses fixed sampling defaults; `langchain-google-genai` logs a non-fatal warning that `temperature` is ignored.
- Live integration evaluation requires a valid `GEMINI_API_KEY` and internet access, and takes ~5–8 minutes for all 12 cases.
- Raw runtime JSONL traces (`logs/agent_traces.jsonl`) and temporary `evaluation/results/*.{json,md}` outputs are excluded via `.gitignore`; this document serves as the permanent Git-tracked record.
- No persistent cross-session memory or semantic LLM-as-a-judge evaluator is implemented yet.

---

## Reproducing These Results

```bash
source .venv/bin/activate

# Unit tests
pytest -v

# Offline deterministic mock evaluation (no API key required)
python -m evaluation.test_runner --mode mock

# Live Gemini + DDGS integration evaluation (requires GEMINI_API_KEY in .env)
python -m evaluation.test_runner --mode integration
```
