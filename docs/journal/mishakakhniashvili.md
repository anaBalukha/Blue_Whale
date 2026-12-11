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
