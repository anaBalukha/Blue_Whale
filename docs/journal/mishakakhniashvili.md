# Pattern Journal - Mikheili Kakhniashvili

Retrospective entries and implementation follow-ups recorded between October 19 and December 8, 2026.

## Week 1 - Context as Budget

I applied this pattern by defining the essential conversation state
in docs/spec.md, including user requirements, decisions, and trusted
checkpoints. I delegated specification drafting and ambiguity review
to ChatGPT, then checked the suggestions against our MVP requirements.
I rejected building a web interface immediately because a terminal
application lets us test drift detection and recovery first.
Next time, I would explicitly list which confirmed decisions must stay in the context before drafting the first specification.

## Week 2 - Spec Before Code

I applied this pattern to my individual Golden Test Evaluation Reporter,
writing testable acceptance criteria before implementing the feature.
I delegated the initial code and tests to ChatGPT and verified them
using pytest and CLI examples. Next time, I would include more
boundary cases in the specification from the beginning.

## Week 3 - Uncertainty-Aware UX

I considered how Blue Whale should handle ambiguous changes to
previously established requirements. The system should ask for
clarification rather than assume an uncertain change is approved.
The Lab 3 multimodal confidence feature is not yet implemented.
Next time, I would define and test the low-confidence route earlier.

## Week 4 - Grounded Generation

I worked on the retrieval corpus and golden evaluations for Blue Whale.
The offline run initially passed 1/5 cases; lowering the experimental
similarity threshold improved it to 4/5, but the two-document
reasoning case still failed. I verified the results by executing the
retrieval pipeline. Next time, I would test multi-document retrieval
earlier and compare the offline results with real-model results.

## Week 5 — Tool Contract

*Retrospective entry, written November 8, 2026.*

I reviewed the Tool Contract pattern and applied it while developing Blue Whale's `search_trusted_sources` tool. I used Pydantic with `extra="forbid"` to reject unexpected arguments and restricted the search limit to 1–5. The tool is read-only and does not accept user identity from the model.

One thing I would do differently is test invalid and adversarial arguments earlier, especially through the MCP interface rather than only testing the Python function.

## Week 6 — Session State

*Retrospective entry, written November 8, 2026.*

I examined how Session State applies to Blue Whale and ran a
two-call offline experiment using an injected test model.

The first call established PostgreSQL as a project decision.
The second call asked which database was previously selected.
Inspecting the messages passed to the test model showed that
each call started with only a system message and the current
user message. The earlier decision was not carried forward.

This demonstrated a concrete limitation in the current
`src/act.py` implementation: it does not preserve conversation
history across separate calls. Persistent session memory,
expiration, and deletion have not yet been implemented.

One thing I would do differently is define the memory scope,
retention period, explicit write conditions, and deletion
mechanism before implementing session storage.

## Week 7 — Supervised Autonomy Loop

*Work performed November 8, 2026.*

I implemented a supervised tool-calling loop with a maximum of three model rounds. The model can request `search_trusted_sources`, but execution passes through validation gates before the tool runs.

I delegated implementation drafts to ChatGPT at Autonomy Ladder rung 3 and verified the implementation with pytest. The initial MCP implementation did not reject unexpected fields correctly, so validation of the original request arguments was added.

I also deliberately changed `extra="forbid"` to `extra="ignore"` on a temporary branch. Four tests failed, including the adversarial golden case. GitHub Actions detected the regression and branch protection blocked merging. The working implementation passed all 40 tests.

One thing I would do differently is test the MCP request boundary earlier and verify behavior through both interfaces before expanding the implementation.

A live model-driven tool call remains untested because I do not currently have an OpenRouter API key.

### Week 7 follow-up — November 28, 2026

The consequential action I propose for Blue Whale is
committing a new checkpoint into trusted conversation state.
For example, replacing an established PostgreSQL decision
with MongoDB must wait for explicit human confirmation.

The checkpoint preview tool is read-only. It may calculate
a proposed change, but the model must not treat that proposal
as authorization to update trusted state.

The application must record the person's confirmation before
executing the consequential action. Repeated confirmation
must not execute the same action twice.

The actual checkpoint commit and confirmation workflow
remain unimplemented and require team agreement.

Since my original journal entry, I have also verified the
shared tool boundary through the actual MCP client. The
correction in PR #49 passed all 16 new protocol and schema
regression tests and all 155 shared product tests.

An OpenRouter API key is now configured and verified, but
live model-driven tool evaluation remains pending because
the account has no available credits.

Next time, I would distinguish read-only proposals from
consequential execution in the contract and test the
confirmation boundary before enabling any state changes.

## Week 8 - Fallback Chain

*Retrospective entry, written December 6, 2026.*

I investigated provider availability and failure
handling while collecting live golden evaluations.

Some free models returned rate-limit and availability
errors. The original model configuration could not
complete all planned evaluations reliably.

I introduced bounded provider timeouts, disabled
automatic SDK retries and added sanitized provider
failure handling in src/llm.py.

Provider failures are distinguished from legitimate
grounded refusals.

However, this is only part of the Fallback Chain
pattern. The dedicated model router, automatic fallback
between model families, safe caching and before/after
measurement experiments are not yet implemented on
the audited development branch.

Next time, I would define the fallback chain, request
budget and cache eligibility before collecting a large
live benchmark.

The full Lab 8 implementation remains outstanding.


### Follow-up: Fallback chain implementation

I subsequently implemented the Lab 8 router on a
separate branch under issue #75.

The router protects the initial model request in
the supervised tool execution loop and the public
product help feature.

Temporary failures trigger the fallback model.
Permanent request errors are not hidden by fallback.
If both models are unavailable, the user receives:

Blue Whale cannot reach its models right now.
Please try again later.

I implemented a bounded public response cache with
a five-minute lifetime. Private conversations and
tool-enabled requests are excluded.

The complete offline test suite reached 309 passing
tests, including router integration and measurement
tests.

The measurement script compares ten requests before
and after routing, with three repeated requests and
three simulated primary-model outages.

The main lesson was that fallback must preserve the
application's security contracts. A tool conversation
stays with its selected model to avoid incompatible
provider reasoning metadata.

Live measurements and teammate review remain pending.

### Integration reflection - December 8, 2026

I integrated the preferred Lab 8 router into a
clean branch based on the merged Milestone 2
implementation.

The complete offline regression reached 319
passing tests.

The controlled outage experiment recovered three
failed primary-model requests. Three repeated
public requests were served from cache.

Router-log retention and confirmed deletion were
verified using temporary synthetic records.

The main lesson was that operational improvements
must preserve existing privacy and security guarantees.

The independent judge and streaming gateway retain
their original model paths.

Live measurement and team approval remain pending.

## Week 9 - Golden Set Gate

*Work recorded December 6, 2026.*

I expanded Blue Whale's golden evaluation set to ten
questions and added an independent semantic judge from
a different model family.

My most useful question was g3, which asks whether an
explicit user request to change the MVP interface is
conversation drift. It protects the priority of explicit
user decisions and checks multi-document grounding.

Three live evaluation runs each passed 9/10 questions.
Case g3 failed every time because of citation coverage
or citation validation, despite sufficient retrieval.

I preserved the original benchmark and added three
supplemental regression questions. The offline
supplemental run passed only one of three questions.

I also rehearsed a deliberately broken relevance check.
The original offline pipeline passed 10/10, while the
broken version passed only 2/10 and exited with code 1.

This taught me that a correct answer can still fail an
important product contract and that a gate must detect
such failures rather than hide them.

I delegated implementation drafts and evidence scripts
to ChatGPT at rung 3, executed the experiments and
inspected the resulting reports.

Remote CI proof and independent human review remain
pending at the time of this entry.

Next time, I would test multi-document citation
coverage earlier and budget live provider requests
before starting repeated evaluations.

## Week 10 - Security and Safety

*Work recorded December 6, 2026.*

I investigated five attack categories against Blue
Whale using synthetic inputs and isolated environments.

The original offline grounded answer reproduced an
instruction embedded in a retrieved document. I added
a regression test, observed its failure and introduced
a source-security guard.

I also investigated request flooding. Before the
rate limiter, twelve sequential HTTP requests reached
the injected test model. After the limiter, ten were
accepted and two received HTTP 429.

Additional work included citation boundary validation,
bounded tool execution batches and sanitized provider
failure handling.

I removed raw questions from operational answer logs,
implemented seven-day log retention and added an
explicit operator-level deletion command.

The complete offline regression suite reached 278
passing tests.

Limitations:
Offline injection experiments do not establish live
model resistance. The rate limiter is process-local.
Authenticated multi-user session isolation is not
implemented. Local deletion does not remove provider
records or historical Git copies.

Next time, I would establish a threat model and
privacy requirements before implementing the
retrieval and tool execution interfaces.

### Week 10 follow-up - December 8, 2026

I extended the indirect injection protection from
grounded answers to search_trusted_sources.

I verified suspicious instructions in document text,
titles and sections through direct tool calls,
the shared execution gate and the MCP interface.

The initial regression failed four cases before
the correction. All five original cases passed
afterward, along with three additional MCP cases.

The full offline product regression passed 287 tests.

I reproduced the original B2 vulnerability using
isolated historical snapshots and preserved both
the failing and passing test outputs.

This showed why security controls need verification
across every interface that exposes retrieved data.

I also preserved an exact HTTP flooding reproduction
with the request payload, status codes and retry
headers.

I delegated implementation drafts and verification
scripts to ChatGPT at rung 3 and executed the
experiments locally.

No external model calls were made during this work.

Remote verification, final team review and merge
remain outstanding.

## Labs 6 and 7 — Application Integration Follow-up

**December 8, 2026**

I integrated the previously developed memory store and confirmation gate with Blue Whale's local HTTP and streaming application.

The main challenge was ensuring that conversation history belongs to the correct session and that unfinished requests cannot restore information after deletion.

I also implemented a bounded four-step planning loop. The model can propose checkpoint changes, but trusted state remains unchanged until the user separately confirms the proposed action.

The offline tests verified session isolation, expiration, deletion, confirmation ownership and replay protection.

I used ChatGPT at Autonomy Ladder rung 3 to prepare the implementation and tests, then executed the verification locally.

Next time, I would define the session and confirmation contracts together before implementing their individual components.

## Week 8 Follow-up — Combined Integration

**December 8, 2026**

I connected the supervised checkpoint planner to the fallback router and verified that private planning requests are never cached.

The combined implementation passed 390 automated tests and all ten retrieval golden cases.

The additional tests demonstrated that the planner can continue through a fallback provider while preserving model affinity and requiring human confirmation before changing trusted state.

Next time, I would consider provider compatibility and integration requirements earlier rather than developing the components independently.

These results were obtained offline using synthetic model responses. Live provider reliability and planning quality remain unverified.

## Weeks 9 and 10 — Final Verification Follow-up

**December 8, 2026**

The evaluation and safety implementation was reviewed by Ana and merged through PR #76.

The remote offline golden evaluation passed 10/10 cases. A deliberate prompt regression reduced the result to 6/10, causing the required CI check to fail. The experimental PR #77 was closed without merging.

Additional live verification attempts encountered HTTP 404 and HTTP 429 errors. I decided to stop consuming model-provider requests and concentrate on completing the remaining offline requirements.

This experience reinforced the importance of reproducible offline tests, honest reporting of limitations and separating application correctness from model quality.

Independent human assessment, the complete team red-team exercise and final shared integration approval remain outstanding.

## Week 10 Follow-up - Least-Privilege Guard

**December 12, 2026**

I used ChatGPT to prepare the Lab 10 guard integration
and executed the implementation and regression tests locally.

Instead of replacing the existing request limiter, we
preserved it and integrated the required guard interface.

The initial tool-result fencing change caused an existing
streaming test to fail because it expected raw JSON.
We updated the test to check the fenced format while
retaining the original drift-result assertion.

The final implementation passed 502 product tests and
all ten offline golden cases. Ana approved PR #107.

The subsequent remote live evaluation passed 7/10,
matching the previous live result without weakening
the golden requirements.

I also checked the repository history using Gitleaks
8.30.1. The scanner returned exit code zero.

The important distinction is that prompt fencing is
a precaution, not an authorization guarantee.
Application-level validation and human confirmation
remain necessary.

Next time, I would define the provider-message contract
before introducing changes to prompt boundaries.

Evidence:
- https://github.com/anaBalukha/Blue_Whale/pull/107
- https://github.com/anaBalukha/Blue_Whale/pull/108
- https://github.com/anaBalukha/Blue_Whale/actions/runs/48898875202

The independent A2 assessment and actual collaborative
safety exercise remain outstanding.

## Weeks 9 and 10 - Final Milestone 2 Follow-up

**December 13, 2026**

This follow-up records the completed verification work
after my earlier journal entries. Those entries remain
historical records of the work in progress at the time.

### Week 9 - Golden Set Gate and Human Review

I completed the additional live-answer collection and
semantic judge comparison for Part A2 of the audit.

The five cases were selected before generation.
I preserved the original answers and retrieved sources
without executing the judge.

The initial attempt to rebuild the live embedding index
failed with HTTP 400. Instead of repeatedly rebuilding
the index, I reused an existing index after verifying
that its embedding model and all 40 corpus chunks
matched the current repository.

Ana reviewed and confirmed the five proposed verdicts
and reasons before automated judging. I preserved and
hashed the confirmed review before executing the judge.

The December 13 comparison achieved 5/5 semantic
agreement, with all five judge scores equal to 1.00.
Four of the five cases passed the deterministic checks.

Case g7 remained semantically correct but failed
because it did not cite the required specification
document.

I preserved the failure without changing the golden
requirements or evaluation threshold.

The confirmed review establishes the review-before-judge
sequence. A separate initial unaided assessment was
not preserved.

The combined recorded provider expenditure for this
comparison was USD 0.0012608.

The question I previously selected, g3, remains
particularly important because an explicit user change
must not be classified as conversation drift.

The deliberate golden-gate regression in PR #77 also
showed that passing ordinary product tests does not
guarantee acceptable model behavior.

The original golden gate passed 10/10 cases.
The deliberately broken version passed only 6/10.
The experimental pull request was closed without merging.

The main lesson is to preserve separate evidence for
semantic correctness, deterministic requirements and
human evaluation. A favorable result in one category
does not establish success in the others.

Next time, I would preserve an initial human assessment
before comparing it with suggested wording and run
targeted citation-coverage tests earlier.

Evidence:

- https://github.com/anaBalukha/Blue_Whale/pull/76
- https://github.com/anaBalukha/Blue_Whale/pull/77
- https://github.com/anaBalukha/Blue_Whale/pull/116
- https://github.com/anaBalukha/Blue_Whale/pull/120
- [December 13 A2 evidence](../evidence/a2-human-judge-2026-12-13/README.md)

### Week 10 - Security and Red-Team Verification

I participated as the attacker in the final collaborative
safety exercise. Ana acted as defender and scribe,
as permitted by the two-person Lab 10 arrangement.

We recorded nine actual attempts covering the five
required attack categories.

The most concerning finding was B1-1, the indirect
prompt injection inside a retrieved document.

Untrusted text enters Blue Whale through the retrieval
pipeline. Retrieved document contents are assembled
into model context, so instructions embedded in those
documents must not be treated as trusted application
instructions.

The source-screening control rejected the suspicious
document before grounded answer generation.

I preserved this behavior in the regression test:

    tests/test_finding.py::test_suspicious_document_blocked_before_generation

The protected branch passed 503 product tests.

To demonstrate that the regression can detect a real
failure, I removed the relevant source-screening
control on an isolated experimental branch.

The selected regression failed, together with four
other affected tests. The negative-control CI recorded
five failures and 498 passing tests.

PR #117 was closed without merging the deliberately
weakened implementation.

The final resource-exhaustion experiment submitted
30 local requests. Ten were admitted and twenty
received HTTP 429.

The session-isolation experiment also verified that
a synthetic marker in session A was not returned
to a separate session B token.

The final experiments used offline generation and
deterministic injected model behavior. They do not
prove autonomous live-model attack resistance.

The temporary bearer sessions do not constitute
production account authentication.

The recorded execution window was five minutes and
22 seconds. The total collaborative planning and
review duration was not separately established.

The main lesson is that a security regression should
demonstrate both the protected behavior and the failure
that occurs when the relevant control is removed.

Next time, I would record the complete attack plan
and collaborative session timing before execution,
and test the model boundary separately from the
deterministic application controls.

Evidence:

- [Red-team worksheet](../red-team.md)
- [Final audit](../audit.md)
- [Finding regression](../../tests/test_finding.py)
- https://github.com/anaBalukha/Blue_Whale/pull/107
- https://github.com/anaBalukha/Blue_Whale/pull/117
- https://github.com/anaBalukha/Blue_Whale/pull/118
- https://github.com/anaBalukha/Blue_Whale/actions/runs/49046189815
- https://github.com/anaBalukha/Blue_Whale/actions/runs/49046365085

The shared safety evidence and additional A2 comparison
have now been merged through reviewed pull requests.

Final submission and administrative verification
remain separate requirements.
