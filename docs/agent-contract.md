# Blue Whale - Supervised Autonomy Contract

Status: proposed local Lab 7 implementation.
Team approval and application integration pending.

1. Goal: recover or update the latest valid trusted checkpoint
   without silently overriding explicit user decisions.
2. Allowed model tools: search_trusted_sources,
   answer_from_trusted_sources, check_decision_drift and
   preview_checkpoint_update.
3. Human approval required: committing a proposed checkpoint.
4. Execution budget: the existing act loop permits at most three
   model rounds and four tool calls per round.
5. Before approval: the person sees the current checkpoint,
   proposed decisions and the changes that would be committed.

## Proposed confirmation behavior

- A pending proposal has an application-generated action ID.
- One pending proposal is permitted per session.
- A new proposal invalidates the previous pending proposal.
- Proposals expire after 300 seconds.
- Confirmation accepts a stored action ID, not new decisions.
- Successful confirmation consumes the proposal.
- Repeated confirmation performs no additional write.
- The expected checkpoint version and generation must still match.
- Rejecting or expiring a proposal does not modify trusted memory.
- Session deletion removes both checkpoint and pending proposals.

## Trust boundary

The model cannot authorize its own state change.
The application must verify session ownership and genuine
human approval before invoking ConfirmationGate.confirm.

The existing read-only tools remain unchanged.
This draft is not yet connected to the model execution loop
or a public confirmation endpoint.

## Remaining integration

- Team approval of the state and agent contracts.
- Application-owned session identity.
- An integrated bounded agent that parks checkpoint proposals.
- A human confirmation interface accepting action IDs only.
- End-to-end offline tests and one real-model demonstration.
