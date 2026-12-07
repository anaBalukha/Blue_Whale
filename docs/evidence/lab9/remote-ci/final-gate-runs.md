# Remote golden gate verification

Date: December 8, 2026, Tbilisi time.

## Healthy control

- PR: https://github.com/anaBalukha/Blue_Whale/pull/76
- Commit: 380b9c2f5c3ef19b2a950e422b6e096ed2dbff00
- Pull-request CI:
  https://github.com/anaBalukha/Blue_Whale/actions/runs/47940239603
- Push CI:
  https://github.com/anaBalukha/Blue_Whale/actions/runs/47940231327

Both workflows succeeded.

Observed pull-request job output:

    287 passed in 2.11s
    indexed 23 chunks from data/corpus with offline/trigram-hash -> data/index
    10/10 passed · pass rate 1.00 · threshold 0.7

Job:
https://github.com/anaBalukha/Blue_Whale/actions/runs/47940239603/job/147051530807

## Deliberate regression

- PR: https://github.com/anaBalukha/Blue_Whale/pull/77
- Commit: ffd7f3da29a9844421db81a0da5c650bd97a3e11
- Parent: f059c1f
- Pull-request CI:
  https://github.com/anaBalukha/Blue_Whale/actions/runs/47940841039
- Push CI:
  https://github.com/anaBalukha/Blue_Whale/actions/runs/47940273020

Both required offline workflows failed specifically at
the golden evaluation step.

Dependency installation, ordinary tests and retrieval
index construction succeeded.

Observed pull-request job output:

    287 passed in 2.31s
    indexed 23 chunks from data/corpus with offline/trigram-hash -> data/index
    FAIL  g2   factual   What is the target drift detection accuracy?
            did not mention '85%'
    FAIL  g6   factual   What is the target recovery success rate for confirmed drift cases?
            did not mention '80%'
    FAIL  g8   edge      Recovery faild after detecting drift. Should Blue Whale regenerate again or warn the user?
            did not mention 'once'
    FAIL  g10  format    What is the target post-recovery consistency rate?
            did not mention '90%'
    6/10 passed · pass rate 0.60 · threshold 0.7
    Process completed with exit code 1.

Job:
https://github.com/anaBalukha/Blue_Whale/actions/runs/47940841039/job/147053622371

## Deliberate one-line change

File: src/answer.py.

```diff
-    raw = llm(PROMPT.format(sources=format_sources(hits), question=question),
+    raw = llm(PROMPT.format(sources=re.sub(r"\b\d+%|\bonce\b", "", format_sources(hits), flags=re.I), question=question),
```

Commit:
https://github.com/anaBalukha/Blue_Whale/commit/ffd7f3da29a9844421db81a0da5c650bd97a3e11

The golden questions, scoring rules and threshold
were not changed by the deliberate regression.

## Merge protection

The GitHub pull-request interface displayed both
offline CI checks as required and failed.

The interface also required at least one approving
review from a reviewer with write access.

GitHub displayed "Merging is blocked" and disabled
the squash-and-merge button.

PR #77 was closed without merging on December 8, 2026
at 03:07 Tbilisi time.

The deliberate regression commit ffd7f3d was verified
not to be an ancestor of origin/main.

The healthy prompt preparation remained present in main.

## Separate live evaluation results

Healthy live workflow:
https://github.com/anaBalukha/Blue_Whale/actions/runs/47940240004

Deliberately broken live workflow:
https://github.com/anaBalukha/Blue_Whale/actions/runs/47940841285

Both successfully built a live retrieval index.

Both failed during golden evaluation with:

    src.llm.ProviderUnavailable: Model provider request failed.
    Process completed with exit code 1.

These live failures are provider interruptions,
not evidence of a successfully completed semantic
evaluation or of the intended deliberate regression.

The A1 gate demonstration uses the completed
deterministic offline CI runs instead.

Earlier completed live evaluation reports remain
separate answer-quality evidence.
