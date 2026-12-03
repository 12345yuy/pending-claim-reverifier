"""
pending_claim_reverifier
------------------------

Pure logic (no I/O) and I/O helpers for re‑verifying pending claims.

Pure functions:
    decide_status(exit_code, stdout, expect_substring=None) -> str
    drop_closed(claims, statuses) -> list
    summarize_statuses(statuses) -> dict
    is_checkable(claim) -> bool

I/O helpers (marked # --- I/O ---):
    run_check(claim, timeout_s=10) -> dict
    load_claims(path) -> list
    main() – CLI entry point
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# ----------------------------------------------------------------------
# Pure functions (no I/O)
# ----------------------------------------------------------------------


def decide_status(
    exit_code: Optional[int],
    stdout: str,
    expect_substring: Optional[str] = None,
) -> str:
    """
    Determine claim status.

    - ``unknown``: the command never ran (``exit_code`` is ``None``).
    - ``closed``: exit code 0 **and** either no expectation or the expected
      substring appears in ``stdout``.
    - ``open``: any other situation (non‑zero exit or missing expectation).
    """
    if exit_code is None:
        return "unknown"
    if exit_code == 0 and (expect_substring is None or expect_substring in stdout):
        return "closed"
    return "open"


def drop_closed(claims: List[Dict[str, Any]], statuses: List[str]) -> List[Dict[str, Any]]:
    """
    Return a list of claims whose status is *not* ``closed``.
    ``claims`` and ``statuses`` must be parallel sequences.
    """
    return [c for c, s in zip(claims, statuses) if s in ("open", "unknown")]


def summarize_statuses(statuses: List[str]) -> Dict[str, int]:
    """
    Count occurrences of each status and add a ``total`` key.
    """
    summary: Dict[str, int] = {"open": 0, "closed": 0, "unknown": 0}
    for s in statuses:
        summary[s] = summary.get(s, 0) + 1
    summary["total"] = len(statuses)
    return summary


def is_checkable(claim: Dict[str, Any]) -> bool:
    """
    A claim is checkable if it defines a non‑empty ``check`` string.
    """
    check = claim.get("check", "")
    return isinstance(check, str) and bool(check.strip())


# ----------------------------------------------------------------------
# I/O helpers
# ----------------------------------------------------------------------  # --- I/O ---


def run_check(claim: Dict[str, Any], timeout_s: int = 10) -> Dict[str, Any]:
    """
    Execute ``claim['check']`` in a shell.

    Returns a dict with:
        - ``claim_id`` (original ``claim['id']``)
        - ``exit_code`` (int or ``None`` on timeout/exception)
        - ``stdout`` (captured text, empty on failure)
        - ``status`` (derived via :func:`decide_status`)
    """
    cmd = claim.get("check", "")
    expect = claim.get("expect")
    try:
        completed = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        exit_code = completed.returncode
        stdout = completed.stdout or ""
    except subprocess.TimeoutExpired:
        exit_code = None
        stdout = ""
    except Exception:
        exit_code = None
        stdout = ""

    status = decide_status(exit_code, stdout, expect)
    return {
        "claim_id": claim.get("id"),
        "exit_code": exit_code,
        "stdout": stdout,
        "status": status,
    }


def load_claims(path: Path) -> List[Dict[str, Any]]:
    """
    Load a JSON file containing a list of claim objects.
    """
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("Claims file must contain a JSON list")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Re‑verify pending claims and drop those that are closed."
    )
    parser.add_argument(
        "--claims",
        required=True,
        type=Path,
        help="Path to JSON file with pending claims",
    )
    parser.add_argument(
        "--out",
        required=True,
        type=Path,
        help="Path to write filtered claims and summary (JSON)",
    )
    args = parser.parse_args()

    claims = load_claims(args.claims)

    results = []
    statuses = []
    for claim in claims:
        if is_checkable(claim):
            res = run_check(claim)
        else:
            # No check → unknown status
            res = {
                "claim_id": claim.get("id"),
                "exit_code": None,
                "stdout": "",
                "status": "unknown",
            }
        results.append(res)
        statuses.append(res["status"])

    kept_claims = drop_closed(claims, statuses)
    summary = summarize_statuses(statuses)

    output = {"kept": kept_claims, "summary": summary}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, sort_keys=True)


if __name__ == "__main__":
    main()
