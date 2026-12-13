# Blue Whale — Team AI Delegation Log

## Entry 1 — Lab 4 retrieval and grounding

**Task:** Implement document indexing, hybrid retrieval, citation
validation, refusal handling, offline tests and golden evaluations.

**Delegated to:** ChatGPT (GPT-6), Autonomy Ladder rung 3.
The implementation was adapted from the professor's Lab 4
CampusPulse RAG reference to the Blue Whale project.

**Context provided:** Blue Whale's project specification,
three approved project documents, five golden questions
and the professor's RAG reference.

**Plan check:** The team selected the project corpus, offline
testing approach and golden cases. A dated record of formal
pre-code plan approval was not retained; this is a process gap.

**What came back wrong:** An attempted distinct-document retrieval
improvement introduced incorrect indentation in src/retrieve.py,
causing a Python SyntaxError. After correction, the reasoning
golden case g3 still failed to cite both required documents.

**Caught by:** Running python -m compileall, pytest and the
offline golden evaluation. The initial strict-threshold offline
baseline passed 1/5 cases. The later run with an experimental
0.30 score threshold passed 4/5. Case g3 remained a failure.

**Decision:** Fix the syntax error and retain the working
implementation with the known g3 limitation explicitly
documented. PR #9 was reviewed and merged with green CI.

**Human verification:** Mikheili ran the code and tests.
Ana reviewed and approved the team feature PR.

**AGENTS.md:** Existing grounding and no-weakening-goldens
rules were retained; no additional change is claimed here.

**Time spent:** Not measured reliably.

**Additional live-model evidence:** Ten real OpenRouter
chat calls were recorded in logs/usage.jsonl through PR #14.
Seven produced successfully parsed JSON responses; three
produced parsing errors. These were chat-only calls and
must not be represented as a complete live RAG evaluation.

## Follow-up

- Make document-diverse retrieval pass golden case g3.
- Run the complete golden set with real model calls.
- Record actual embeddings and full RAG request usage.
- Keep the failing baseline as evidence rather than removing it.


## Entry 2 — HW2 Tool Contract and MCP — 8 November 2026

**Owner:** Mikheili Kakhniashvili, Eval Keeper.

**Delegated to:** ChatGPT (GPT-6), Autonomy Ladder rung 3.

**Task:** Implement trusted-source retrieval, strict tool contracts,
MCP integration, supervised tool calling, and offline golden tests.

**What went wrong:** The original MCP implementation accepted
unexpected fields. One golden case also confused retrieval with
answer generation.

**Verification:** I ran tests, investigated both failures, and
corrected the implementation. The final version passed 40 tests.

**Red CI experiment:** I deliberately changed extra="forbid" to
extra="ignore". Four tests failed. GitHub Actions detected the
regression and branch protection blocked merging.

**Human review:** Ana approved and merged product PR #20.
Write-up PR #22 was separately reviewed and merged.
The deliberately failing PR #21 was closed without merging.

**Limitation:** No live model call was tested because an
OpenRouter API key was unavailable.

**Next time:** Test the MCP validation boundary earlier.

## Entry 3 — Ana HW2 Drift Tool — 8 November 2026

**Owner:** Ana Balukhashvili, Repo Keeper.

**Delegated to:** ChatGPT (GPT-6), Autonomy Ladder rung 3.

**Task:** Wrap the existing `src/drift_core.py` comparison
function as a read-only, validated model-callable tool.
Integrate it with the existing function-calling registry
and MCP server.

**Scope:** Ana's new tool, strict input contract, MCP
registration, five golden cases, unit tests, and
repository contract documentation.

**What went wrong:** The initial generated integration
script failed at an assertion while trying to update
the assistant's system prompt. The source and MCP
registration had already been written successfully.

**Correction:** I repaired the prompt integration without
repeating the earlier file-generation commands.

**Environment issue:** The first test attempt used system
Python without pytest. Activating the project's virtual
environment resolved this.

**Verification:** Six direct-tool tests, three MCP tests,
eleven tool-golden checks, and the full 63-test project
suite passed locally. Ana's four HW1 tests also passed.

**Security:** The tool refuses model-supplied
`user_changes`. It compares supplied prior decisions but
cannot independently authenticate their origin.
The caller must supply genuinely trusted state.

**Limitations:** No live-model tool invocation or external
MCP-host demonstration is claimed. GitHub CI and teammate
review are still required.

**Next time:** Inspect exact integration anchors before
running automated edits, and verify the active Python
environment before testing.

**Time spent:** Not measured reliably.


## Structured drift benchmark — Issue #31

**Date:** 2026-11-24

**Owner:** Mikheili Kakhniashvili, Eval Keeper.

**Delegated to:** ChatGPT, Autonomy Ladder rung 3.

**Task:** Create a reproducible structured drift benchmark,
evaluation runner, regression tests and updated evaluation
documentation.

**Context:** Blue Whale's specification, existing drift checker,
Design Review accuracy target and GitHub issue #31.

**Plan:** Use 50 synthetic cases across five categories.
Specify expected labels separately from the function under test.
Measure classification accuracy and exact conflict fields.

**What went wrong:** The initial execution used system Python
instead of the project's virtual environment. The benchmark
ran successfully, but pytest and Pydantic were unavailable.
The documentation corrections therefore did not execute.

**Correction:** Activate the existing virtual environment and
repeat verification and documentation updates.

**Measured result:**

- Cases: 50.
- Correct classifications: 50.
- Accuracy: 100.0%.
- Exact case pass rate: 100.0%.
- Accuracy target: 85.0%.
- False positives: 0.
- False negatives: 0.

**Evidence:** evals/results/drift-structured-baseline.json

**Limitations:** The cases are synthetic, with expected labels
specified separately from the checker. They are not an
independent sample of real conversations. The benchmark
does not establish natural-language extraction accuracy,
authorization correctness, recovery success or consistency.

**Human review:** Teammate review and merge are pending.

**Next time:** Verify the Python environment before starting
a multi-stage implementation.

## Streaming and application interface - Issue #33

Date: 2026-11-24

Owner: Ana Balukhashvili, Repo Keeper.

Delegated to: ChatGPT, Autonomy Ladder rung 3.

Task: Implement the streaming gateway, bounded streamed
conversation, HTTP endpoints and offline tests.

Context: Lab 5 and Lab 6 requirements and the existing
Blue Whale tool executor and model gateway.

What went wrong: The initial implementation omitted
the streaming gateway. Test collection failed because
stream() could not be imported. The MCP server was
initially sought in the wrong VS Code workspace.

Correction: Install the missing gateway and open
the Blue Whale workspace explicitly.

Verification: Six new tests passed. All 74 project
tests passed. Both external MCP demonstrations succeeded.
The offline stream produced multiple fragments and
one usage entry containing TTFT.

Evidence: docs/streaming-evidence.md.

Limitations: Live model execution, persistent memory
and consequential-action confirmation remain pending.

Next time: Verify module imports and workspace configuration
before running integration tests.

Teammate review: pending.
## Entry 4 — Leqso HW2 `preview_checkpoint_update` — 24 November 2026

**Owner:** Aleksandre Giorgashvili (@lexokodavs), Spec Keeper.

**Delegated to:** Autonomy Ladder rung 3. Which assistant, if any, drafted the first version of PR #35 (commit `84a434e`, whose message records "5 failures -> 85 passed" while fixing tests) was not recorded. The hardening pass (commit `6fc047e`) was done with Claude Code (Claude Opus 5.5).

**Task:** Wrap the HW1 checkpoint merge as a read-only tool that previews the next versioned checkpoint, registered for function calling and MCP, with five golden cases.

**Plan check:** The hardening plan was written up and approved by me before any implementation file was edited.

**What went wrong:**
- `previous_version` had no upper bound: `10**30` was accepted.
- 8 + 8 decisions produced a 16-decision checkpoint that the tool itself refuses as input.
- The MCP function declared `previous_version: int`, so the MCP door advertised no bounds.
- The first test that compared the two doors compared a schema with itself.
- The adversarial golden used a meaningless `invalid_extra_field`.

**Caught by:** Calling `call_tool()` with out-of-range inputs by hand. A new test comparing the bounds and patterns the two doors actually advertise failed on the MCP schema.

**Correction:** Version bounded to 0..1000000; oversized merges and version overflow refused with model-actionable messages; MCP signature reuses the `CheckpointVersion` type; golden a1 injects `authorized: true`.

**Evidence Rule:**
- **Test:** `tests/test_lexo_checkpoint_tool.py::test_forged_identity_or_approval_never_runs` and golden `lexokodavs` a1 fail if `extra="forbid"` is removed.
- **Log entry:** every call writes one line to `logs/tools.jsonl` (`tool`, `ok`, `error`, `caller_type`, `latency_ms`; no decision values).

**Red CI experiment:** `extra="forbid"` → `extra="ignore"` on a throwaway branch, PR #37. Seven tests failed in run 45453240515. The required `test` check blocked the merge. PR closed unmerged and branch deleted.

**Human review:** Product PR #35 approved by @mishakakhniashvili and merged. Write-up PR #36 merged.

**Verification:** 110 tests passed locally and in CI on `main`.

**Limitations:** Offline only; no live-model tool call. The tool previews; nothing commits a confirmed checkpoint yet.

**Time spent:** Not measured reliably.

## Entry 5 — Leqso HW1 post-grading corrections — 24 November 2026

**Owner:** Aleksandre Giorgashvili (@lexokodavs).

**Delegated to:** Claude Code (Claude Opus 5.5), Autonomy Ladder rung 3, after I approved the plan. The original October build agent is unknown and is recorded as such in `hw1/lexokodavs/delegation.md`.

**What went wrong:**
- Merge-conflict markers had been left in `hw1/lexokodavs/spec.md` by merge `f6f4cdf`.
- The spec described a nested `user_changes` shape that the code refuses.
- The builder silently ignored unknown fields such as `"authorized": true`.
- The tests only passed from the repository root.

**Caught by:** Reading the file on `main`; running the nested and `authorized` payloads; running pytest from another folder (4 failed).

**Correction and verification:** PR #38. The builder now refuses unknown fields. Against the old code the two new tests fail; with the fix all 14 HW1 tests pass, from any folder.

**Limitation:** HW1 tests are not part of CI (`pytest -q tests`); they are run explicitly.

## Independent streaming evaluation - Issue #42

Date: 2026-11-24

Owner: Mikheili Kakhniashvili, Eval Keeper.

Delegated to: ChatGPT, Autonomy Ladder rung 3.

Task: Write independent streaming regression tests and
verify incremental HTTP delivery through a local server.

Context: Lab 6, PR #41, the existing tool safety gates
and the streaming interface contract.

Verification: Eight independent tests passed.
The full suite passed 124 tests.
Real local HTTP delivery was verified using a controlled
offline model stream. The first token reached the client
before the simulated model was allowed to finish.

Evidence: docs/streaming-eval.md and
evals/results/stream-transport-offline.json.

Limitations: No live provider requests were made.

Next time: Verify streaming over an actual HTTP connection
in addition to using an in-process HTTP test client.

Human review: pending.

## Citation validation correction - Issue #46

Date: 2026-11-28

Owner: Mikheili Kakhniashvili, Eval Keeper.

Delegated to: ChatGPT, Autonomy Ladder rung 3.

Task: Reproduce and repair citation validation defects
identified during the independent repository audit.

Context: Lab 4 grounding requirements and the existing
retrieval pipeline, citation checker and offline generator.

What went wrong: Uncited sentences could pass validation
because the original sentence splitter was too restrictive.
The first correction also accepted citation-only answers
and missed some unspaced sentence boundaries.

Correction: Introduce conservative sentence parsing,
require citations at sentence ends and reject citation-only
answers. Update the offline generator accordingly.

Verification: Two rounds of regression testing reproduced
four failures each. After correction, all 15 citation
tests and all 139 project tests passed.

All seven Misha HW1 tests and all five offline RAG golden
cases also passed.

Evidence: docs/citation-validation-evidence.md and
evals/results/2026-11-28-0401-offline-k5.json.

Limitations: Citation placement is verified, not semantic
support. No live model requests were made.

Next time: Test citation association using lowercase
sentences, newline boundaries and malformed formatting
before accepting the implementation.

Human review: pending.

## MCP protocol boundary correction - Issue #48

Date: 2026-11-28

Contributor: Mikheili Kakhniashvili

Delegated to: ChatGPT, Autonomy Ladder rung 3.

Task: Correct MCP validation bypass, unsafe validation
errors, missing audit records and shared schema mismatch.

Context: Lab 5 tool contracts, HW2 and the independent
repository audit.

What went wrong: SDK argument validation could reject
requests before the shared application gate executed.
Published schemas did not fully describe runtime rules.

Correction: Route MCP execution through the shared strict
gate and publish the same input schema through both
interfaces. Add the missing decision-key schema restriction.

Verification: The initial diagnostic checked 13 requests
and reproduced defects in ten cases.

The regression suite initially produced 13 failures
and three passes.

After correction, all 16 new protocol tests, all 16
existing MCP tests and all 155 project tests passed.

All five offline RAG golden cases also passed.

Evidence: docs/mcp-boundary-evidence.md,
tests/test_mcp_protocol_boundary.py and
evals/results/2026-11-28-0419-offline-k5.json.

Limitations: In-memory MCP transport verification.
No live model requests were made.

Next time: Verify the actual protocol boundary,
sanitized errors, audit count and complete published
schemas instead of checking rejection alone.

Human review: pending.

## README reproducibility correction - Issue #54

Date: 2026-11-28

Owner: Ana Balukhashvili, Repo Keeper.

Delegated to: ChatGPT, Autonomy Ladder rung 3.

Task: Correct outdated setup instructions, implementation
status and evaluation references in the README.

Context: Existing application, CI configuration, shared
tool contracts and recorded regression evidence.

Correction: Document reproducible offline commands,
all three read-only tools, HTTP and SSE interfaces,
and unfinished product requirements.

The original Design Review was preserved and labeled
as a historical snapshot.

What went wrong: The initial clean-tree verification
produced 17 test collection errors because the local
virtual environment lacked required dependencies.

Resolution: Explicitly select the repository's Python
executable and install dependencies from requirements.txt.

All dependency imports passed and pip check reported
no broken requirements.

Final verification in a clean copy of the tracked tree:

- Shared product tests: 155/155 passed.
- Offline index: 23 chunks.
- Offline RAG goldens: 5/5 passed.
- Git whitespace validation: passed.

Limitations: The verification reused an existing virtual
environment after installing its missing dependencies.
It was not a completely new virtual environment.

No product code, dependency requirements or CI
configuration changed.

No live model requests were made.

Next time: Verify the Python executable and dependency
imports before starting clean-tree regression tests.

Human review: pending.

## Shared Lab 5 grounded-answer tool - Issue #57

Date: 2026-11-28

Driver: Ana Balukhashvili, Repo Keeper.

Delegated to: ChatGPT, Autonomy Ladder rung 3.

Task: Implement a separate shared Lab 5 tool by wrapping
the existing grounded answer function.

Context: Lab 5 instructions, docs/tool-contracts.md,
AGENTS.md, existing answer pipeline, function-calling
registry and MCP server.

Plan: Define and commit the contract first, write tests,
observe the red phase, implement the tool, then rerun
the same tests and the complete regression suite.

Contract commit: 101bd29.

What came back wrong: The initial implementation script
introduced an unnecessary blank line at the end of
src/contracts.py.

Caught by: git diff --check.

Correction: Remove the trailing blank line without
changing the implementation or weakening tests.

Verification:

- Test-first red phase: 17 expected failures.
- Green phase: 17/17 passed.
- Shared team tool goldens: 5/5 passed.
- All tool goldens: 20/20 passed.
- Golden coverage test: passed.
- Full product regression: 178/178 passed.
- Offline RAG regression: 5/5 passed.

Evidence: docs/lab5-team-tool-evidence.md.

Decision: Retain the existing validation and audit gate,
reuse the grounded answer pipeline and register a fourth
read-only tool.

No new dependencies, CI configuration changes or
modifications to individual HW2 tools.

No paid model calls were made.

AGENTS.md: Existing tool safety rules were retained.

Limitations: External host and live model verification
remain pending. The nested model call may add cost.
Citation checks do not prove semantic entailment.

Next time: Verify whitespace immediately after each
generated file change and check nested model usage
accounting before production deployment.

Human review: pending.


## HW2 schema edge-case correction - Issue #61

Date: 2026-11-28

Driver: Mikheili Kakhniashvili, Eval Keeper.

Delegated to: ChatGPT, Autonomy Ladder rung 3.

Task: Reproduce and correct remaining shared validation
edge cases and improve retrieval failure instructions.

What went wrong: The published regex schemas accepted
certain trailing-newline inputs that runtime validation
rejected. The empty-corpus error lacked a recovery step.

Verification before implementation: 7 failed, 13 passed.

Correction: Explicitly reject line terminators in published
schemas without changing the existing runtime patterns.
Provide an actionable empty-corpus failure message.

Verification after implementation:

- Selected regression tests: 20/20 passed.
- Protocol and error tests: 30/30 passed.
- All tool goldens: 20/20 passed, plus coverage.
- Full product suite: 185/185 passed.
- Offline RAG goldens: 5/5 passed.
- Compilation, dependency and whitespace checks passed.

Evidence: hw2/mishakakhniashvili/evidence.md.

No new dependencies, CI changes, paid API calls or changes
to other individual tools' business logic.

Next time: Check published schema behavior against runtime
validation for boundary inputs before exposing a tool.

Human review: required before commit and merge.

## Lab 9 golden evaluation gate - Issue #74

Date: 2026-12-06

Driver: Mikheili Kakhniashvili, Eval Keeper.

Delegated to: ChatGPT, Autonomy Ladder rung 3.

Task:
Expand the golden set, implement an independent
semantic judge, verify evaluation behavior and
prepare a mandatory CI golden gate.

Human responsibility:
Execute commands, inspect actual results, preserve
evidence and decide which changes to accept.

What went wrong:
Some free provider models returned rate-limit or
availability errors. The initial judge configuration
also failed to produce consistently readable JSON.

Correction:
Use available free models from different families,
structured judge output, bounded requests and
resumable evaluation collection.

The original ten-question benchmark was preserved.

Observed live results:
- Run 1: 9/10.
- Run 2: 9/10.
- Run 3: 9/10.
- All 21 evaluated semantic judgments passed.
- Case g3 failed in all three runs.

Human-approved AI-assisted reviews agreed with the
judge on five out of five cases in Runs 1 and 2.
These are not independent human assessments.

Corrective golden questions:
r1, r2 and r3 in evals/failure-regressions.yaml.

Supplemental offline results: 1/3 passed.

Local gate rehearsal:
- Unchanged implementation: 10/10 passed.
- Deliberately inverted relevance condition: 2/10.
- Broken gate exit code: 1.
- Threshold remained 0.70.
- Development branch was unaffected.

Evidence:
- docs/evidence/lab9/
- evals/failure-regressions.yaml
- Commit d57967a: live evaluation evidence.
- Commit d4f476b: local gate rehearsal.

Limitations:
The local gate rehearsal does not replace remote
GitHub Actions proof. Independent human assessment,
remote CI verification and final merge remain pending.

Next time:
Validate provider availability and structured output
before collecting full evaluation runs. Include
multi-document citation coverage from the beginning.

Human review: pending.

## December 8 retrieval security follow-up

Date: 2026-12-08.

Driver: Mikheili Kakhniashvili, Eval Keeper.

Related work: Milestone 2, Issue #74 and PR #76.

Delegated to: ChatGPT, Autonomy Ladder rung 3.

Task:
Investigate remaining indirect injection exposure in
the trusted retrieval tool, prepare regression tests
and preserve reproducible security evidence.

Human responsibility:
Execute the proposed commands, inspect observed
results and decide which implementation to accept.

What went wrong:
The original source-security guard protected grounded
answers, but suspicious retrieved instructions could
still be returned through search_trusted_sources.

The initial regression produced four failures and
one passing benign control.

Correction:
Apply the existing source-security guard before
serializing retrieved document content, titles
and sections.

Fix commit: 2262b0d.

Verification:
- Initial security regression after correction: 5/5.
- Additional MCP injection cases: 3/3.
- Combined security and MCP verification: 37/37.
- All tool goldens: 21/21.
- Full offline regression: 287/287.

Additional verification:
The original indirect injection regression was
reproduced against historical commits 02fdbd4
and a382751.

The vulnerable implementation failed the named test.
The corrected implementation passed the same test.

Flooding was also reproduced using twelve identical
HTTP requests against each historical implementation.

Before throttling: twelve HTTP 200 responses.
After throttling: ten HTTP 200 and two HTTP 429
responses with Retry-After headers.

Documentation commits:
- 9747b96
- 6814e0e

Evidence:
- docs/audit.md
- docs/evidence/retrieval-security/
- docs/evidence/b2-reproduction/
- docs/evidence/flooding-reproduction/

What needed correction during delegation:
Captured pytest output contained trailing whitespace.
The repository evidence copy was normalized without
changing its substantive content. The raw external
evidence was preserved.

Limitations:
These are deterministic offline experiments.
They do not establish general live-model injection
resistance or distributed rate-limit protection.

The latest retrieval-tool fix still requires remote
CI verification and teammate review.

Next time:
Apply source-security tests to every retrieval output
boundary when introducing the original control.

Human review: teammate PR review pending.

## Lab 8 fallback chain - Issue #75

Driver: Mikheili Kakhniashvili.

Delegated to: ChatGPT, Autonomy Ladder rung 3.

Task:
Implement bounded fallback routing, safe public
response caching, product integration and reproducible
before/after measurements.

Human responsibility:
Execute implementation commands, inspect changes,
run tests and accept or reject the resulting work.

Implementation:
- Two configurable free models from different families.
- Maximum two attempts per initial routed request.
- Thirty-second SDK timeout per attempt.
- No fallback on invalid or unauthorized requests.
- Safe degraded response when models are unavailable.
- Public cache with 300-second TTL and 128-entry limit.
- No private conversation or tool-response caching.
- Model affinity after a tool conversation starts.
- Router logs included in retention and deletion.

What needed correction:
The existing model gateway sanitized provider errors
without preserving whether they were temporary.

Correction:
Preserve retryable classification and HTTP status
without exposing raw provider error contents.

Product integration:
- src/act.py
- src/public_help.py

Verification:
- Twelve router unit tests passed.
- Five router integration tests passed.
- Two public-help tests passed.
- Two measurement tests passed.
- Full offline regression: 309 passing tests.

Measurement design:
Ten public-help requests with three repeats and three
simulated primary-model failures.

Limitations:
Live model compatibility and actual measurements
remain pending. Offline simulated outcomes are not
live performance evidence.

Next time:
Design failure classification and cache eligibility
before integrating the provider gateway.

Human review: pending teammate PR review.

### Integration follow-up - December 8, 2026

Integrated the preferred router from fc12b27 into a
separate worktree based on main at 4597e93.

Actual verification:

- 30 focused Lab 8 tests passed.
- 319 complete product tests passed.
- 20 privacy regression tests passed.
- 21 tool golden tests passed.
- 50/50 structured drift cases passed.
- 10/10 retrieval golden questions passed.

Controlled measurement:

- Ten requests in each configuration.
- Three simulated primary-model failures.
- User-visible errors decreased from three to zero.
- Successful requests increased from seven to ten.
- Three fallback answers and three cache hits.
- No external API calls.

The experiment used an injected synthetic model.
Live latency, model compatibility and production
cost remain unverified.

The original Lab 8 branch was preserved.
Main was not modified.

Team agreement and repository review remain pending.

## Labs 6 and 7 - Offline application integration

Date: December 8, 2026.

Delegation level: Rung 3, AI-assisted code generation
with human execution and review.

### Task

Integrate the existing checkpoint store and confirmation
gate with the local HTTP and streaming application.

Preserve existing read-only tools, retrieval behavior,
MCP contracts and Milestone 2 security controls.

### AI contribution

ChatGPT proposed the session architecture and supplied
implementation scripts, HTTP endpoints, deterministic
test models and regression tests.

### Human verification

Misha executed the integration commands and test suites,
and inspected the resulting source changes.

Actual results:

- Memory and confirmation baseline: 35 tests passed.
- Session component: 10 new tests passed.
- HTTP memory integration: 12 new tests passed.
- HTTP planner integration: 12 new tests passed.
- Complete memory and agent suite: 69 tests passed.
- Complete product suite: 356 tests passed.

Ana's earlier streaming implementation remains the
foundation of the conversation interface.

### Decisions and limitations

The proposed implementation uses temporary in-process
sessions and separately confirmed checkpoint writes.

The new endpoints and shared state contracts require
team approval before merging.

No external model requests were used in this integration.

Evidence: docs/evidence/lab67/verification.md

## Retrospective Lab 4 corpus correction

Task: Audit the original Lab 4 corpus against the
published course requirements and expand it safely.

Agent: ChatGPT, used for audit, implementation
suggestions and regression-test preparation.

Autonomy: Rung 3, AI-assisted implementation with
operator-executed verification.

Finding: The original corpus contained only three
documents instead of the required minimum of ten.

Correction: Prepare seven reference documents from
existing project documentation, with source provenance.

Review findings: The first candidate excerpts retained
an outdated fixed log count and incorrectly described
explicit document version metadata.

Verification: Corrected both statements and added
nine permanent offline regression tests.

Results: 10 documents, 40 chunks, 296 passing product
tests and 10/10 passing original golden cases.

Evidence: docs/evidence/lab4-corpus/verification.md.

No external model requests were made. The original
historical milestone tags remain unchanged.

## December 9 final integration follow-up

The team approved the shared Labs 6-8 architecture.

Misha reported unanimous team agreement, which was
documented in Decision 004.

The backup Spec Keeper synchronized the specification,
AGENTS.md and shared implementation contracts.

Ana approved the final revision of PR #83.

Merged main commit: c7989698.

Verified main CI:

https://github.com/anaBalukha/Blue_Whale/actions/runs/48171369646

Final observed results:

- Product regression: 399/399 passed.
- Offline retrieval goldens: 10/10 passed.
- Corpus: ten documents and 40 indexed chunks.

The remaining three retrospective milestone tags
were published at the verified main checkpoint.

PR #78 was closed as superseded.
Issue #75 remains open for live verification.

ChatGPT assisted with documentation reconciliation
and verification commands.

No additional external model requests were made.

Historical delegation entries remain unchanged.

## December 9 retrospective review verification

Historical entries above preserve the status observed
when each entry was originally written.

A subsequent GitHub audit verified the following
reviewed and merged pull requests.

| Task | PR | Reviewer | Merge commit | Successful CI |
|---|---|---|---|---|
| Structured drift benchmark | #32 | anaBalukha | 8eed816 | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/45418677260) |
| Streaming application | #41 | mishakakhniashvili | 55969fc | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/45462895754) |
| Streaming evaluation | #43 | anaBalukha | afe1787 | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/45465939184) |
| Citation validation | #47 | anaBalukha | 698542b | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/46085941040) |
| MCP validation boundary | #49 | anaBalukha | 7f2c96f | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/46087700291) |
| README reproducibility | #55 | mishakakhniashvili | 0482d71 | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/46089748417) |
| Shared Lab 5 tool | #58 | mishakakhniashvili | 2d65c7d | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/46091549438) |
| HW2 schema hardening | #62 | anaBalukha | 7653ffe | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/46095960368) |
| Milestone 2 evaluation and safety | #76 | anaBalukha | 4597e93 | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/47944381669) |
| Combined Labs 6-8 | #83 | anaBalukha | c798969 | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48171369646) |
| Lab 4 corpus expansion | #85 | anaBalukha | 3b6e9b2 | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48166958679) |

All listed approvals and merge commits were checked
against GitHub.

This follow-up confirms repository review outcomes.
It does not retrospectively certify that every
original plan-review gate was completed.

Independent human assessment, live-model verification
and the remaining team security review are separate
outstanding requirements.

No historical entries, test expectations or milestone
tags were modified.

## December 9 retrospective evidence - Labs 2 and 3

This entry records verifiable historical repository
facts. It does not recreate missing contemporaneous
delegation records or human approvals.

### Lab 2 - First team implementation slice

Original implementation author: anaBalukha.

Product PR:
https://github.com/anaBalukha/Blue_Whale/pull/8

The original PR describes:

- Structured comparison of trusted decisions and AI proposals.
- Explicit user overrides.
- Invalid-input handling.
- Privacy-conscious JSONL logging.
- Six passing tests.

The original delegation description states that the
implementation was adapted from Ana's completed HW1
and independently verified.

Verified repository evidence:

- Formal approval by mishakakhniashvili.
- Merge commit: 473b532.
- Successful main CI:
  https://github.com/anaBalukha/Blue_Whale/actions/runs/39340277502

The subsequent first-slice specification and agent
instruction update was merged through PR #12:

https://github.com/anaBalukha/Blue_Whale/pull/12

Merge commit: 35c5d95.

Successful main CI:
https://github.com/anaBalukha/Blue_Whale/actions/runs/39460838830

Historical limitations:

- A dated pre-code plan approval was not verified.
- The order in which the reviewer read tests and code
  was not independently established.
- No dedicated contemporaneous Lab 2 delegation-log
  entry was located.
- The product integration preceded the HW1 deadline;
  any grading implications belong to the instructor.

### Lab 3 - Multimodal implementation

Original implementation author: lexokodavs.

Product PR:
https://github.com/anaBalukha/Blue_Whale/pull/13

Merge commit: 878abb2.

Successful main CI:
https://github.com/anaBalukha/Blue_Whale/actions/runs/39486753019

The repository establishes that the multimodal
implementation was merged and its existing automated
tests passed.

The original PR delegation and review checklist
contains unfilled fields. No formal review submission
was returned during the retrospective inspection.

The original agent, pre-code plan approval,
delegation difficulties and review procedure
cannot be established from the available PR evidence.

The original implementation author should supply
any genuine additional historical evidence and
document subsequent multimodal corrections separately.

Passing historical CI does not establish successful
live image extraction or correct handling of every
confidence-policy boundary.

### Scope of this retrospective entry

The original historical artifacts remain unchanged.
No missing historical approvals, model calls or
delegation experiences have been fabricated.

This entry was added during the December 9 audit,
not during the original labs.

## December 11 repository review follow-up

This records verified repository outcomes, not reconstructed pre-code
plan approvals or private reviewer activity. AI assistance was used in
preparing changes, tests and experiment instructions. The actual human
operator ran the local experiments; human checkpoint confirmation was
recorded separately from model output.

| Work | PR | Approval | Merge | Main CI |
|---|---|---|---|---|
| Structured claim grounding | #95 | anaBalukha | 4ba9af1 | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48681155770) |
| Controlled manual live evaluation | #96 | anaBalukha | 07ea8dd | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48681779217) |
| Free router and live feature evidence | #97 | anaBalukha | 8117efe | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48687080862) |
| Bounded recovery pilot | #98 | anaBalukha | aa331bf | [CI](https://github.com/anaBalukha/Blue_Whale/actions/runs/48690384327) |

The first prompt-only grounding experiment and first recovery pilot did
not meet their thresholds. Subsequent results and limitations are preserved
in the audit, recovery documentation and live feature evidence. These
reviews do not establish independent judge assessment or a completed
three-person safety exercise.

## December 11 · Lab 3 vision correction (issue #105, Leqso)

- **Task:** fix the Lab 3 validation, routing, offline and preprocessing defects found by the audits (AUD-005/006).
- **Agent / model:** Claude Code (Claude Opus 5.5). **Rung:** 3.
- **Context given:** root `AGENTS.md`, the team `docs/multimodal-spec.md` and `docs/confidence-policy.md`, the course Lab 3 templates, and the audit defect list.
- **Plan:** three ACs, proposed before any code; Leqso approved them (Gate 1) on 2026-12-11. They are recorded in issue #105.
- **Red first:** `tests/test_lab3_vision.py` was written before the fix. On `81f0b77` it gave **41 failed, 6 passed**. The 6 passes are positive controls: the 0.6 boundary, case-insensitive match, unrelated → rejected, confidence 0 and 1 allowed, fixtures unchanged.
- **What the tests caught:**
  - a high-confidence `null` value was accepted
  - a `MongoDB` value with `PostgreSQL` evidence was accepted
  - confidence NaN, -0.1 and 1.5 were accepted
  - offline mode invented the same clean result for the grocery-list fixture
  - a `_processed` file was written beside the input, and dotted directory names broke the path
  - PNG bytes could be sent as `image/jpeg`
- **Caught in the agent's own first fix:** validating the schema first sent an `unrelated` document with missing fields to `review`. The existing `test_decide_rejected` caught it. The code was changed so that not-applicable is checked first; the test was kept as it was.
- **Tests changed, with reasons:** `tests/test_multimodal.py` asserted two of the defects (a derivative file on disk, and the invented offline result). It now asserts the specified behaviour instead. The tracked derivative `tests/images/clean_processed.jpg` was removed; the four original fixtures are unchanged.
- **After:** targeted 55 passed; full offline suite 487 passed with the network disabled and no key.
- **Limits:** no real image was sent to a model. Lab 3 Checkpoints 1–2 (a real clean/degraded extraction with a usage line) are still deferred.

## December 12 - Lab 10 guard integration

- Driver: mishakakhniashvili.
- Intended reviewer: anaBalukha.
- AI assistance: ChatGPT prepared the implementation and test changes.
- Context: existing HTTP limiter, model gateway, grounded generation,
  session and confirmation contracts, and the course Lab 10 instructions.
- Task: integrate the required guard without replacing working
  authorization controls.
- Verification: Misha executed the supplied changes and regression tests.
- Initial result: 494 product tests and 10/10 offline golden cases passed.
- What came back wrong: the first tool-observation fencing change
  caused one existing streaming test to fail because it parsed the
  complete fenced observation as raw JSON.
- Correction: preserve the original semantic assertion, verify both
  delimiters and RULE, then parse the enclosed JSON.
- Verified intermediate result: 500 product tests, 25 individual HW1
  tests and 10/10 offline golden cases passed.
- Additional work: fence structured session, planning, recovery and
  judge inputs while preserving the existing authorization rules.
- Limitations: no paid model requests were made in these guard batches.
  Live prompt behavior and the actual team exercise remain separate.
- Review and CI evidence will be linked after the PR is completed.

## December 12 - Live vision classification correction

- Driver: mishakakhniashvili.
- Intended reviewer: anaBalukha.
- AI assistance: ChatGPT prepared the experimental script,
  diagnosed the classification issue and proposed the prompt correction.
- Baseline: four successful live requests, one correct route.
- Defect: project decision sheets classified as unrelated.
- Correction: explicit document classification instructions.
- Script issue: the initial file writer appended a literal newline
  escape, causing import errors. Misha corrected it and reran the tests.
- Verification: 502 product tests and 10/10 offline golden cases.
- Live rerun: four correct routes on the same four photographs.
- Combined measured provider cost: $0.0313284.
- Limitation: the same examples were used for prompt correction.
- Evidence: docs/evidence/multimodal-2026-12-12/README.md.

## December 12 - A2 human and semantic judge comparison

- Driver: mishakakhniashvili.
- Human assessor: Ana Balukhashvili.
- AI assistance: ChatGPT prepared the evidence collection,
  validation and comparison scripts and supplied comparison suggestions.
- Task: preserve five fresh live answers and compare the
  human-reviewed verdicts with the semantic judge.
- Verification: original answers, retrieved sources and
  completed review matched the preserved evidence hashes.
- Result: 5/5 agreement; all semantic judge scores were 1.00.
- Deterministic checks: 2/5 passed.
- Decision: retain all existing golden requirements and
  preserve the three deterministic failures.
- Limitation: the reviewer reported making her own judgments
  before consulting suggestions; initial unaided notes were
  not separately preserved.
- Evidence: docs/evidence/a2-human-judge-2026-12-12/README.md.
- Repository review was pending when this entry was written.
- Ana subsequently approved PR #116, merged at 5aad003.
- The accompanying evidence preserves the human-assessment limitation.

## December 13 - Milestone 2 final safety evidence

- Driver and attacker: mishakakhniashvili.
- Defender and scribe: anaBalukha.
- Task: complete the five red-team categories and
  produce the B2 finding regression and CI evidence.
- Tooling: ChatGPT supplied execution scripts,
  documentation suggestions and regression code;
  Misha executed the commands and Ana confirmed
  her participation and defender assessments.
- Initial issue: offline tool calling returned HTTP 503
  without an injected test model.
- Correction: use the existing deterministic model
  injection interface; preserve the inconclusive results.
- Evidence: nine actual attempts across five categories.
- Flood result: 30 requests, ten admitted and twenty
  rejected with HTTP 429.
- Selected finding: B1-1, suspicious retrieved instructions.
- New regression: tests/test_finding.py.
- Protected verification: 503 product tests passed.
- Negative-control verification: five failed,
  498 passed; selected regression failed as intended.
- Green CI: https://github.com/anaBalukha/Blue_Whale/actions/runs/49046189815
- Red CI: https://github.com/anaBalukha/Blue_Whale/actions/runs/49046365085
- Throwaway PR: https://github.com/anaBalukha/Blue_Whale/pull/117
  closed without merging.
- Limitations: offline model simulation, temporary
  session identities and unrecorded total collaborative
  planning/review duration.
- Production changes: none in the final evidence branch.

## December 13 - Additional A2 comparison

- Driver: mishakakhniashvili.
- Human reviewer: Ana Balukhashvili.
- Task: collect five fresh live answers and compare the
  confirmed human assessment with the semantic judge.
- Tooling: ChatGPT prepared the execution and validation
  scripts and proposed assessment wording for review.
- Initial issue: the live index rebuild returned HTTP 400
  before any answers were collected.
- Correction: reuse an existing live embedding index after
  checking the embedding model and all 40 corpus chunks.
- Review: Ana confirmed all five proposed verdicts and
  reasons before the automated judge was executed.
- Verification: original answers, review packet and
  confirmed assessment were hashed before judging.
- Result: 5/5 semantic agreement and 4/5 deterministic checks.
- Remaining failure: g7 did not cite project/blue-whale-spec.
- Decision: retain the original golden requirements and
  unchanged 0.70 semantic threshold.
- Limitation: a separate initial unaided assessment was
  not preserved for this comparison.
- Combined recorded provider cost: USD 0.0012608.
- Evidence: docs/evidence/a2-human-judge-2026-12-13/README.md.
- Production implementation changes: none.
