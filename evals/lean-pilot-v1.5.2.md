# Lean core candidate: measured pilot (2026-12-30)

Comparison: previous v1.5.2 candidate `ebdb764` vs lean candidate, same GPT-6.2 Astra Medium, Codex CLI 0.180.0-alpha.5.1 on Windows; fresh read-only single-turn prompts, identical tasks, no tools, exact graders. This is a prompt-level comparison, not a native skill activation or proof of end-to-end savings for every workload. All generated code was reviewed for safe, pure functions and executed against separately fixed cases. No private projects or data were used.

| Quality / work | Previous candidate | Lean candidate |
|---|---:|---:|
| Six exact-answer tasks (pay, reconciliation, revision, paused Go, iOS route, composition) | 6/6 | 6/6 |
| Two-stage executable ledger and transfer code tests | 22/22 | 22/22 |
| Total tokens, six tasks | 87,646 | 78,136 |
| Total tokens, code stages | 30,425 | 27,280 |
| Combined total tokens (including cached) | 118,071 | 105,416 |
| Combined uncached input | 42,529 | 29,877 |
| Sum elapsed seconds (fresh calls) | 56.35 | 54.83 |

Observed in these eight paired prompts: 10.72% less combined total token usage; 29.75% less uncached input; no quality regression. This is not a subscription price or fixed future savings estimate. Core SKILL.md size changed from 9,977 bytes to 4,703 bytes (52.86% smaller); file size is not a token metric. All 14 core modules retained, specialist reference selection preserved. No tool, native activation, or actual user project latency/generalization claim.

New cooldown check (not part of baseline comparison): lean model correctly returned defer at completed round 3 with last distill at round 1, earliest next round 4. The offline optional session checker covers first use, subsequent rolling cooldown, unknown state, project change, and absence of new evidence. Critical bug fixes and required verification remain immediate and separate. Caller must maintain truthful counters in existing project handoff; the check is read-only.

See `scripts/lean_pilot.py --self-test` for the six paired prompts and explicit opt-in `--run` for the actual model check. Code pilot tested credit/debit, exact duplicates, conflicts, invalid values, insufficient funds, source immutability, sequential events plus transfer atomicity, same-account rejection, duplicate/conflicting transfers and absent source.

### Repeat trials after initial frozen pilot (2026-12-30)

Same frozen six prompt tasks and two executable code stages repeated independently against the same two core texts. All three complete trials: 6/6 prompt + 22/22 code checks per arm, cooldown passed each time. The third requested full trial switched to GPT-6.2 Sol Low; an incomplete extra Astra run was excluded from full-pair results on that change of model, not for its score.

| Model / trial | Prior candidate total | Lean total | Reduction | Uncached reduction |
|---|---:|---:|---:|---:|
| Astra Medium 1 | 118,071 | 105,416 | 10.718% | 29.749% |
| Astra Medium 2 | 118,051 | 105,246 | 10.847% | 30.161% |
| Sol Low 3 | 123,689 | 111,010 | 10.251% | 22.966% |

Within-model comparisons only; 84/84 checks per arm across three complete trials. These are prompt-level/independently executed code artifacts, not a guarantee of model pricing, platform quota, or every project outcome. New market specialization was added later and is separately evaluated in [market-frozen-smoke.md](market-frozen-smoke.md).

