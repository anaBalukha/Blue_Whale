# Blue Whale - State Contract

Status: proposed Lab 6 application integration, verified offline.
Team approval, merge and live demonstration remain pending.

| What we remember | Why | Scope | Lifetime | Written when | Deleted by | Where it lives |
|---|---|---|---|---|---|---|
| Last two completed conversation exchanges | Continue the current conversation | One application-issued session token | Until session expiry, at most 3600 seconds | After a completed eligible response in an opted-in session | DELETE /me/memory, session expiry or restart | In-process SessionStore in src/sessions.py |
| Trusted checkpoint version, generation and explicit decisions | Recover the latest valid conversation state | One application-assigned conversation session; internally hashed key | 3600 seconds after the last authorized write | A trusted application handler confirms and commits a checkpoint | Application calls forget(session); expiration or restart also removes it | In-process MemoryStore in src/memory.py |

## What we never intentionally store

- Raw session identifiers as storage keys.
- API keys and authentication credentials.
- Raw images or audio.
- Full conversation transcripts.
- Cross-session personal preferences.
- Model-generated assumptions as confirmed decisions.

The storage component itself does not classify sensitive
values. The trusted caller must enforce these restrictions.

## Current controls

MemoryStore.recall returns a defensive copy of a session's
checkpoint.

MemoryStore.forget removes that session's entry immediately.

MemoryStore.expire removes expired entries. Reads, writes,
deletion and count operations also prune expired entries.

An expired entry cannot be recalled. Idle expired entries
may remain allocated until the next store operation.

The store is temporary and is cleared on process restart.

## Application user controls

- POST /session issues an unpredictable session token.
- POST /chat accepts that token in X-Session-Token.
- GET /me/memory inspects the associated memory.
- DELETE /me/memory deletes conversation exchanges,
  confirmed checkpoints and pending proposals.

Inspection and deletion do not invoke the model.

Requests without a token remain stateless.
An unknown or expired token is rejected.

The session identifier is hashed for internal storage.
It is not supplied to the model.

Sessions expire 3600 seconds after creation.
The store permits at most 128 active sessions.

Only the last two completed exchanges are retained.
Questions are limited to 500 characters and stored
answers to 2000 characters.

An obvious-sensitive-text filter excludes matching
exchanges from storage. This is a heuristic, not a
general guarantee that arbitrary confidential text
will be recognized.

The active session expires even if an independently
stored checkpoint would otherwise have a later expiry.

Deletion invalidates snapshots so an older unfinished
response cannot restore deleted history.

## Trust boundary

The model must never supply the authenticated identity,
choose another user's session, or authorize its own write.

MemoryStore is an internal storage component, not an
authentication or confirmation mechanism.

The application must verify session ownership and human
authorization before calling commit.

A version or generation mismatch rejects a stale checkpoint
proposal. Every newly created checkpoint receives a random
generation identifier. Recreating expired or deleted memory
does not make proposals from the previous generation valid.

Future confirmation handling must also remove outstanding
proposals when the corresponding session is deleted.

## Contract changes

Any new remembered field requires team agreement, a
decision record and scope, lifetime and deletion tests.

## Offline application verification

The HTTP integration tests in tests/test_session_app.py
verify that:

- The next model prompt receives the previous exchange.
- Another session's history and confirmed checkpoint
  never enter the current session's prompt.
- Inspection and deletion require an issued token.
- Deletion does not call a model.
- Deleted history is absent from the next model prompt.
- Failed and detected-sensitive exchanges are not saved.
- Expired sessions cannot read memory or continue chat.

The current implementation uses process-local bearer
tokens for a local classroom prototype. It does not
provide production account authentication.

Live streaming verification, terminal memory controls,
and the human confirmation endpoint remain outstanding.
