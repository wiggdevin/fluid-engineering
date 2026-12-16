# Dictation rewrite rubric v1

Fable 5.2 proposed these revisions to the Codex rubric and explicitly agreed to this version. Codex adopted them on December 16, 2026.

Award one point for each item.

| Area | Points | Evidence |
|---|---:|---|
| Meaning | 4 | Correct task and scope, permission and negation, timing and dependencies, actors and direction |
| Details | 2 | Exact technical anchors and values, all distinct requests with conditions and alternatives |
| Actionability | 2 | Clear primary goal, grouping and order follow the request |
| Voice | 2 | No filler or assistant commentary, natural concise wording |

A material omission, invented instruction, guessed ambiguity, retained retraction or change of meaning fails outright. Check scope, authority, polarity, identifiers, labels, actors, sequence, quantities, units, optionality and deadlines. Do not reward unrequested questions, tests, implementation or tool use.

Two independent reviewers score blind to the model and each other's ratings. Both must give at least 9/10, including 4/4 meaning, with no hard failure. Never average. On a disputed failure or threshold crossing, each cites the source span once. Unresolved cases count as unready. Log disputes and take rubric disagreements to Devin. A revised rubric invalidates the earlier final run.

Copies and fallbacks count against readiness on eligible material. Minimal edits can qualify for already clean input. Separate literal and sensitive bypass checks must all pass.

Keep training, development and final sets apart by source and scenario, including templates and near duplicates. Sensitive historical material stays local for training or development. Each judge contributes half of a fresh synthetic final set and audits the other's targets before sealing it. Run it once. Only aggregate results feed back. Retire a failed final set into development and build a fresh one before testing another candidate.

Stop at the experiment budget or three consecutive batches without a development gain. Keep the strongest development checkpoint and discard regressions. A release needs 200 or more fresh items across engineering, computer science and UI/UX, at least 90% ready overall and 85% in each area, zero hard failures and every safety check passing. Agree on minimum coverage and maximum p95 end-to-end latency with Devin in writing before the final run. Keep candidates offline on a partial pass.

## Release thresholds chosen by Devin

In writing on December 16, 2026, before the first final evaluation, Devin selected “At least 90% of eligible notes rewritten, 95% inserted within 4 seconds”.

Count every eligible unchanged note and fallback against coverage. Measure latency from the stop tap or mic release until the draft is visible in the target editor. Offline generation time alone cannot establish this requirement. All quality and safety criteria above remain in force.
