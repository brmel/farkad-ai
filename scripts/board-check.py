#!/usr/bin/env python3
"""Board check: a PR may only close issues of the current cycle milestone.

Generated into each product repo as scripts/board-check.py by brmel/portfolio board/vendor.py.
Runs on the Mac or in a cloud session (gh api REST only); never in GitHub Actions.

    python3 scripts/board-check.py --pr 123            # check an open PR's description
    python3 scripts/board-check.py --body pr-body.md   # check a draft description before opening the PR
    python3 scripts/board-check.py --issue 45          # before starting: is #45 in the current cycle?

Passes when every "Closes #N" (or Fixes/Resolves, also owner/repo#N) names an open issue in the
current milestone, i.e. the open milestone titled "Cycle N - <goal>" with the lowest N.
Exit 1 with the reason otherwise: no Closes line, no current cycle, or an issue outside it.
"""
import json
import re
import subprocess
import sys


def gh(path):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"board-check: gh api {path} failed: {r.stderr.strip()[:200]}")
    return json.loads(r.stdout)


def this_repo():
    url = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+/[^/.]+)", url)
    if not m:
        sys.exit("board-check: cannot read the GitHub repo from git remote origin")
    return m.group(1)


def current_cycle(repo):
    cycles = []
    for m in gh(f"repos/{repo}/milestones?state=open&per_page=100"):
        n = re.match(r"Cycle (\d+)\b", m["title"])
        if n:
            cycles.append((int(n.group(1)), m))
    if not cycles:
        sys.exit(f"board-check FAIL: {repo} has no open 'Cycle N - <goal>' milestone; the board is not set up yet. Stop and ask.")
    return min(cycles, key=lambda c: c[0])[1]


def main():
    a = sys.argv[1:]
    repo = a[a.index("--repo") + 1] if "--repo" in a else this_repo()
    cycle = current_cycle(repo)
    if "--issue" in a:
        refs = [(repo, int(a[a.index("--issue") + 1]))]
    else:
        if "--pr" in a:
            body = gh(f"repos/{repo}/pulls/{a[a.index('--pr') + 1]}").get("body") or ""
        elif "--body" in a:
            body = open(a[a.index("--body") + 1]).read()
        else:
            sys.exit(__doc__)
        refs = [(m.group(1) or repo, int(m.group(2)))
                for m in re.finditer(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+([\w.-]+/[\w.-]+)?#(\d+)", body, re.I)]
        if not refs:
            sys.exit('board-check FAIL: the PR names no "Closes #N". Work only on a board issue named in the prompt.')
    bad = []
    for r, n in refs:
        i = gh(f"repos/{r}/issues/{n}")
        ms = (i.get("milestone") or {}).get("title")
        if r != repo or i["state"] != "open" or ms != cycle["title"]:
            bad.append(f"{r}#{n} ({i['state']}, milestone: {ms or 'none'})")
    if bad:
        sys.exit(f"board-check FAIL: not in the current cycle '{cycle['title']}': " + "; ".join(bad)
                 + ". File new work as a new issue; ask the CEO to move it into the cycle.")
    print(f"board-check OK: {', '.join(f'#{n}' for _, n in refs)} in '{cycle['title']}'")


if __name__ == "__main__":
    main()
