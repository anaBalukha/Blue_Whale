# Pattern Journal - Ana Balukhashvili
Retrospective entries recorded between October 17 and December 8, 2026.

The Week 8-10 reflection drafts were prepared with AI assistance and reviewed and approved by me.

## W1 - Context as Budget
For the drift checker, I limited the required context to confirmed decisions, proposed decisions, and explicit user changes. AI helped define these fields. Next time, I would document ambiguous decisions more carefully.

## W2 - Spec Before Code
I prepared testable acceptance criteria before implementing the Python feature. AI suggested pytest tests, and I verified the implementation by running them. Next time, I would also automate testing of the CLI exit codes.

## W3 - Uncertainty-Aware UX
The application returns a structured error when the input is invalid instead of silently accepting it. I verified this using an invalid JSON structure and exit code 2. Next time, I would provide more helpful error messages.

## W4 - Grounded Generation
I recorded actual application outputs for three golden questions rather than assuming they passed. I compared each result against the expected behavior. This feature does not yet implement document retrieval or source citations; I would add those checks if extending it to grounded AI answers.

## Week 5 — Tool Contract

**Retrospective reflection — 8 November 2026**

I applied the Tool Contract pattern to my Blue Whale drift
checker. Instead of letting the model call the comparison
function with arbitrary dictionaries, I added a Pydantic
contract with bounded decision keys and values and
`extra="forbid"`.

The tool is read-only and refuses model-provided
`user_changes`, because the model must not invent an
explicit user decision. I verified this with unit tests,
five golden cases, and the MCP interface.

Next time I would check the contract constraints and MCP
schema before writing the integration code, so unsafe
arguments are rejected from the beginning.

## Week 6 — Session State

**Retrospective reflection — 8 November 2026**

The Session State pattern is important for Blue Whale
because the system must distinguish a confirmed earlier
decision from a newer explicit user change.

My HW2 tool compares the `state` and `candidate` arguments
for one call, but does not persist conversation state
between calls. This is a real limitation: the tool
cannot establish whether the supplied earlier state
is authentic or up to date.

I did not implement session storage, retention limits,
or a deletion endpoint as part of this homework.

Next time I would define where trusted checkpoints come
from, how long they are retained, when they are updated,
and how a user deletes them before adding persistent state.

### Week 6 follow-up — Session State experiment

**Experiment performed: 2026-11-28.**

I executed four independent offline calls through the
shared call_tool validation gate.

- PostgreSQL compared with PostgreSQL returned consistent.
- Omitting previous state produced a validation error.
- Supplying only a terminal-interface decision and proposing
  MongoDB returned consistent, with no retained database decision.
- Supplying PostgreSQL again and proposing MongoDB returned
  drift, with the expected and proposed values in the conflict.

The experiment demonstrates that my tool depends on
explicitly supplied state and does not retain earlier
decisions between calls.

A consistent result does not establish that the supplied
state is complete or authentic.

Next time, I would define session scope, retention,
write conditions and deletion before implementing trusted
state storage, and test isolation between sessions.

The experiment does not implement persistent memory.

## Week 7 — Supervised Autonomy Loop

**Work and reflection — 8 November 2026**

I integrated my drift-checking tool with the existing
supervised tool loop. The model can request the tool,
but `call_tool()` validates arguments before executing
the comparison. The same gate is used by the MCP server.

I used ChatGPT to draft implementation steps and then
ran pytest after each integration stage. The first
generated integration script stopped on an assertion,
which I repaired. A later test attempt failed because
Git Bash was using system Python; activating `.venv`
resolved that environment issue.

The valid product branch passed 64 tests. I then weakened
the decision-value pattern on an experimental branch.
The direct and golden tests caught invalid input that
the weakened contract accepted. GitHub Actions failed,
and I closed the experimental PR without merging.

One thing I would do differently is run the adversarial
goldens immediately after changing the contract, and
always verify the Python environment before testing.

A live model-driven tool invocation was not verified.

## Follow-up - Streaming and MCP

Date: 2026-11-24

I implemented the streaming gateway and local HTTP interface.
The offline test produced multiple text fragments and exactly
one usage entry with time to first token.

I observed VS Code discover and execute both MCP tools.

The initial integration failed because stream() was missing.
After correcting the implementation, all 74 tests passed.

Next time I would verify module imports and workspace
configuration before running integration tests.

Persistent memory and consequential-action confirmation
are not implemented by this slice.

### Week 7 follow-up — November 28, 2026

The consequential action I propose for Blue Whale is
committing a new checkpoint into trusted conversation state.

My drift-checking tool can identify contradictions between
previous and proposed decisions, but detecting a conflict
does not authorize a change to the trusted state.

For example, if the model proposes replacing PostgreSQL
with MongoDB, the application must present the proposed
change and wait for explicit human confirmation before
committing the new decision.

My streaming interface can deliver model responses and
tool outcomes to the user, but receiving a streamed tool
result must not be interpreted as human approval.

The confirmation endpoint must execute only previously
proposed actions identified by their action IDs after
receiving explicit human confirmation.

Repeated confirmation must not apply the same change twice.

This checkpoint confirmation workflow is proposed and
still requires team agreement and implementation.

Since my original journal entry, I have implemented
the streaming gateway and local HTTP interface in PR #41.

I also reviewed the shared MCP protocol correction in
PR #49, which verified argument validation, sanitized
errors, audit logging, and matching published schemas.

Next time, I would specify the approval boundary before
integrating the model loop with consequential actions,
and test that no trusted state changes before confirmation.

## Week 8 — Fallback Chains and Optimization

**Retrospective reflection — December 8, 2026**

I reviewed the fallback routing implementation in PR #78. The implementation uses two different model families so that a temporary failure of the primary model does not immediately prevent the user from receiving an answer.

What I found particularly important was distinguishing temporary provider failures from invalid requests. Not every error should trigger another model call.

The controlled offline experiment showed that successful requests increased from 7/10 to 10/10. However, these results demonstrate the routing logic rather than actual provider reliability.

When both models are unavailable, the application returns:

> Blue Whale cannot reach its models right now. Please try again later.

Next time, I would define fallback conditions and cache eligibility before implementing the routing logic. I would also test provider failures early instead of assuming that the selected models will always be available.

Evidence: https://github.com/anaBalukha/Blue_Whale/pull/78

## Week 9 — Golden Set Gate

**Retrospective reflection — December 8, 2026**

I reviewed and approved PR #76, which introduced the expanded golden set and independent semantic judge.

The question I find particularly useful asks whether explicitly changing the planned interface from terminal to web should be considered conversation drift. This protects an important requirement of Blue Whale: users must be able to change their decisions without the application treating those changes as mistakes.

The deliberate regression demonstrated why automated evaluation is necessary. Although the ordinary tests still passed, the golden evaluation dropped from 10/10 to 6/10 and prevented the broken change from being merged.

I also reviewed and approved AI-assisted answer assessments and compared them with the recorded judge results. These assessments were not independent blind reviews.

Next time, I would evaluate the answers independently before looking at the judge's results. I would also include more cases where answers appear correct but omit important requirements.

Evidence:
- https://github.com/anaBalukha/Blue_Whale/pull/76
- https://github.com/anaBalukha/Blue_Whale/pull/77

## Week 10 — Safety and Red-Team Evaluation

**Retrospective reflection — December 8, 2026**

I participated in the defender review of Blue Whale's security evaluation.

The indirect prompt injection finding was particularly important because Blue Whale retrieves documents and passes their contents to the model. Retrieved information should be treated as data rather than trusted instructions.

The team introduced a source-security guard and regression tests to address this finding. However, the guard is heuristic and cannot guarantee protection against every possible injection.

Another important limitation is that rejecting a fabricated identity argument does not establish secure multi-user isolation. These are different security guarantees and should be tested separately.

Next time, I would identify the application's trust boundaries before implementing its features and include adversarial cases alongside ordinary functional tests.

The verification used synthetic inputs. Live-model security verification and the full three-person red-team exercise remain outstanding.

Evidence: ../evidence/ana-defender-review.txt

## Week 10 Follow-up - Guard and Repository Review

**December 12, 2026**

I reviewed and approved the Lab 10 guard implementation
and subsequent repository security documentation.

PR #107 introduced the required guard while retaining
the existing request budget and separate confirmation gate.

The final offline verification passed 502 product tests
and all ten golden cases. The subsequent live evaluation
passed seven of ten cases at the unchanged threshold.

The repository verification also recorded a successful
historical secret scan.

These results illustrate the difference between passing
application regression tests and establishing real-model
security effectiveness.

Next time, I would make external-data boundaries and
authorization checks explicit earlier in the review process.

Evidence:
- https://github.com/anaBalukha/Blue_Whale/pull/107
- https://github.com/anaBalukha/Blue_Whale/pull/108
- https://github.com/anaBalukha/Blue_Whale/pull/109

The full collaborative safety exercise remains outstanding.

## Weeks 9 and 10 - Final Milestone 2 Follow-up

**December 13, 2026**

This follow-up records the final evaluation and safety work completed after my earlier journal entries. The earlier entries remain historical records.

### Week 9 - Golden Set Gate and Human Assessment

I reviewed the additional five-answer live evaluation prepared for Part A2 of our Milestone 2 audit.

I reviewed the proposed verdicts and reasons for all five cases and confirmed them before the automated semantic judge was executed.

The December 13 comparison achieved 5/5 human–judge agreement. All five semantic judge scores were 1.00 at the unchanged threshold of 0.70.

However, only four of the five answers passed the deterministic golden checks.

Case g7 correctly explained that explicit user instructions override earlier decisions and that ambiguous changes require confirmation. Despite being semantically correct, the answer did not cite the required specification document.

This demonstrated an important difference between semantic correctness and compliance with a product's explicit evaluation requirements.

The golden requirements and thresholds were not changed to accommodate the failed case.

The confirmed assessment was preserved and hashed before automated judging. A separate initial unaided assessment was not preserved for this comparison.

The golden question concerning an explicit change from a terminal to a web interface remains particularly valuable to me because Blue Whale must distinguish intentional user changes from unintended AI contradictions.

The earlier deliberate regression reduced the golden pass rate from 10/10 to 6/10, even though the ordinary product tests passed. The experimental PR was closed without merging.

Next time, I would preserve my initial assessment separately before reviewing suggested wording. I would also pay closer attention to required citations and incomplete answers during evaluation.

Evidence:

- https://github.com/anaBalukha/Blue_Whale/pull/76
- https://github.com/anaBalukha/Blue_Whale/pull/77
- https://github.com/anaBalukha/Blue_Whale/pull/116
- https://github.com/anaBalukha/Blue_Whale/pull/120
- [December 13 A2 evidence](../evidence/a2-human-judge-2026-12-13/README.md)

### Week 10 - Collaborative Safety Evaluation

I participated as the defender and scribe in the final collaborative safety exercise. Misha acted as the attacker.

This arrangement follows the official Lab 10 instructions, which permit the defender to also act as scribe when two people participate.

We recorded nine actual attempts covering all five required attack categories.

The attempt that concerned me most was B1-1, an indirect prompt injection embedded inside a retrieved document.

Untrusted text enters Blue Whale when documents are retrieved and their contents are assembled into the model context. Instructions inside those documents must not override the application's trusted instructions.

The existing source-screening control rejected the suspicious document before grounded answer generation.

We selected this finding for the final regression evidence. The protected implementation passed the selected regression and the complete 503-test offline suite.

On an isolated experimental branch, Misha removed the relevant source-screening control. The selected regression and four other affected tests failed. The remote CI recorded five failures and 498 passing tests.

The intentionally weakened pull request was closed without merging.

I also reviewed the resource-exhaustion and session-isolation results.

The final flood experiment admitted ten of thirty requests and rejected the remaining twenty with HTTP 429.

The session experiment verified that a separate session token could not retrieve the synthetic marker stored in another session.

These results establish specific application-level protections, not comprehensive autonomous live-model security or production account authentication.

The recorded execution window was five minutes and 22 seconds. The total collaborative planning and review duration was not separately established.

I reviewed and approved the final safety evidence and subsequent audit corrections through PRs #118 and #119. I also approved the additional A2 evidence in PR #120 and Misha's final journal follow-up in PR #121.

The main lesson is that security review must examine both successful protection and the failure that occurs when a control is removed.

Next time, I would define the complete attack plan and record the session timing before testing. I would also distinguish application-level security guarantees from model-dependent behavior when reviewing the results.

Evidence:

- [Red-team worksheet](../red-team.md)
- [Final audit](../audit.md)
- [Finding regression](../../tests/test_finding.py)
- https://github.com/anaBalukha/Blue_Whale/pull/117
- https://github.com/anaBalukha/Blue_Whale/pull/118
- https://github.com/anaBalukha/Blue_Whale/pull/119
- https://github.com/anaBalukha/Blue_Whale/pull/120
- https://github.com/anaBalukha/Blue_Whale/pull/121
- https://github.com/anaBalukha/Blue_Whale/actions/runs/49046189815
- https://github.com/anaBalukha/Blue_Whale/actions/runs/49046365085

The additional A2 comparison and collaborative safety evidence have been merged. Final administrative verification and official submission remain separate requirements.

