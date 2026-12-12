#!/usr/bin/env python3
"""Run a command under the Mac-wide gate lock, so two products never run emulators or Playwright at once.

Generated into each product repo as scripts/gate-lock.py by brmel/portfolio board/vendor.py.
    python3 scripts/gate-lock.py flutter test integration_test
"""
import fcntl
import subprocess
import sys

LOCK = "/tmp/brmel-gate.lock"

if len(sys.argv) < 2:
    sys.exit("usage: gate-lock.py <command> [args...]")
with open(LOCK, "w") as f:
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(f"gate-lock: another gate holds {LOCK}; waiting", file=sys.stderr, flush=True)
        fcntl.flock(f, fcntl.LOCK_EX)
    sys.exit(subprocess.call(sys.argv[1:]))
