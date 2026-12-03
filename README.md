# pending-claim-reverifier

A small shell for one reporting discipline: **never report a pending
item from memory — re-verify it live first.** Each claimed pending
item carries an executable check command. The tool runs every check,
drops the items that turn out already closed, and reports only what
is still open — plus the items it could not check, marked `unknown`
instead of silently kept or silently dropped.

This is a **shell only**: structure, config shape, pure decision
functions, and design notes. It is not a task manager, and it never
decides staleness by age alone.

## Where the idea comes from

This shell is distilled from a real, repeated failure in daily
assistant work in late November 2026: a pending-items list carried
already-closed items forward as if they still needed a decision —
twice in two days (a cancelled service, a settled routing question,
a rejected appeal), because the list was copied from the previous
report instead of re-checked. The fix that stuck was a rule: before
anything is presented as "waiting on you", every item is re-verified
against live state, and closed items are removed the same day.

The differentiating point of this shell is the verification
mechanism, not the list itself: stale-claim scanners infer staleness
from time or from a missing linked pull request; this shell executes
each item's own check command and trusts only the result. An item
with no check command is `unknown` — never silently dropped, never
silently kept as open.

## Design notes

- **Statuses:** `open`, `closed`, `unknown`. `decide_status()` is
  pure: `closed` = exit code 0 **and** (no expectation, or the
  expected substring appears in stdout); `unknown` = the command
  never ran (exit code `None`); anything else is `open`.
- **Age is never evidence.** A claim is not dropped because it is
  old; it is dropped only because its check command just proved it
  closed. Time-based staleness is a guess; execution is a verdict.
- **Unknown is loud.** Items without a check command stay in the
  output with status `unknown`, so the gap (no way to verify) is
  visible instead of hidden.
- **Pure functions vs I/O.** The status decision, the filter, the
  summary, and the checkability predicate are pure; running the
  check commands, loading the claims file, and the CLI live below
  the `# --- I/O ---` marker. A timed-out or crashing check yields
  `unknown`, never `closed`.
- **No real data.** Only `echo` placeholder commands and
  `example.com`-style values appear. Real check commands belong in
  the untracked claims file, never in the repo.

## Usage

```bash
python3 src/pending_claim_reverifier.py --claims /tmp/claims.json --out /tmp/kept.json
```

`/tmp/claims.json` is a JSON list of claims, each with `id`, `title`,
`check` (a shell command; exit 0 means the item is actually closed),
and optional `expect` (a substring that must appear in stdout for
the item to count as closed). The output JSON holds `kept` (the
still-open and unknown claims) and `summary` (counts per status).

## Tests

Tests cover only the pure functions — the status decision is the part
that must not be wrong:

```bash
python3 -m unittest discover -s test -t .
```

10 tests: exit 0 with/without the expected marker, missing marker →
`open`, non-zero exit → `open`, never-ran → `unknown`, the filter
keeps `open` + `unknown` and drops `closed`, summary counts, and
the checkability predicate (missing/blank `check` → not checkable).

## License

MIT — see `LICENSE`.
