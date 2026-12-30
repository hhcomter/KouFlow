# v1.5.2 exploratory pilot (2026-12-30)

## Frozen protocol
Same GPT-6.2 Astra Medium, Codex CLI 0.180.0-alpha.5.1, Windows; new ephemeral single-turn sessions, read-only/no tools, synthetic data, shared seed counted in both arms, three distinct transfer cases (orders, invoice-lines, cross-midnight orders). Raw arm retains verified original history; distill arm generates and renews a <=3-point note after each round, with note cost included. The grader checks four exact fields per task; maximum one repair. All calls completed without tools. This is a prompt-level pilot, not a native skill activation or end-to-end programming benchmark. One matched trajectory alone cannot establish general savings.

| Metric | Raw verified history | Distilled notes, refreshed each round |
|---|---:|---:|
| First-pass / final required fields | 12/12 | 12/12 |
| Repair rounds | 0 | 0 |
| Sum of actual single-turn wall seconds, shared seed included | 21.25 | 43.98 |
| Total native tokens (input + output; shared seed included) | 51,954 | 86,567 |
| Input tokens | 51,780 | 85,860 |
| Cached input | 37,376 | 46,720 |
| Uncached input | 14,404 | 39,140 |
| Output tokens | 174 | 707 |
| Three task calls only (excluding seed & note generation) | 39,905 | 36,449 |

The three task calls used 8.66% fewer total tokens with notes, but generation cost made the full trajectory 66.62% heavier, with equal quality. This tests repeated refresh, **not** a selective once-per-important-event cadence. Do not auto-distill routine iterations; use only when there is genuine new evidence or meaningful handoff value. No automatic skill mutation. The final selective rule remains to be evaluated on actual longer work.

A separate short task (67.5 hours × NT$120) using existing vs proposed root instructions returned NT$8,100 in both, without tools. Baseline 14,399 tokens / 4.657s; candidate 14,562 tokens / 4.641s. No measured improvement; this narrow test cannot prove reduced reference/tool loads. Do not publish a savings claim.

## Prior telemetry correction
Codex resume totals on a thread are cumulative in the tested CLI family. In the earlier worktime task, final reliable totals were 138,314 native baseline and 196,180 KouFlow (not the incorrectly summed 228,393 and 304,793). The observed total-token difference is +41.8%; both passed 26/26 and time was 85.65s vs 113.82s. Cached tokens are a subset; subscription costs are unverified. Windows tool startup disruptions are confounders. The new offline collector distinguishes threads and rejects reset/missing usage.

## Sources
- [OpenAI skills/prompt advice for Astra](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra)
- [OpenAI skill evals](https://developers.openai.com/blog/eval-skills)
- [Anthropic building effective agents](https://www.anthropic.com/research/building-effective-agents)
- [Anthropic agent evals](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)
- [Reflexion research](https://arxiv.org/abs/2303.11366)
- [Codex usage contributor clarification](https://github.com/openai/codex/issues/33189)

