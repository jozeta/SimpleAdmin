# Merging the Windows server (on the Mac)

Everything is on `windows-finish`. It starts from `main` as it was at `c61038e`, so if `main` hasn't
moved the merge is a fast-forward without conflicts. The other `windows-*` branches are the steps
on the way and are all contained in it.

## 1. Fetch and check

```sh
git fetch origin
git checkout windows-finish
python3 build.py --check
python3 -m unittest discover -s tests -t .
SA_SERVER=py python3 -m unittest tests.contract.test_api
npm ci && npx eslint src/ui && npx playwright test
.venv/bin/ruff check .
```

Look hardest at what the two servers share: the page (`src/ui`), the contract suite and its
WebSocket client (`tests/contract/harness.py`), and `src/py/52-files.py` (a few lines).

## 2. Merge

```sh
git checkout main
git merge --ff-only windows-finish
git push origin main
```

The push starts CI, with the new `windows` job for the first time (Windows PowerShell 5.1 and
PowerShell 7). It has never run on GitHub, so its first run may need a correction.

## 3. Before tagging 1.0

- [ ] On Windows, as administrator: `tests/live/Users.Live.Tests.ps1` with `SA_USERS_LIVE=1`.
- [ ] On Windows, as administrator, by hand: stop and start a service, install a Windows update,
      restart from Power, read the Security log, open the page from another device.
- [ ] `VERSION` (still 0.8.0), "Unreleased" in `CHANGELOG.md`, the README's version and "What's new",
      and the Status paragraph in `CLAUDE.md` ("unmerged").
- [ ] Screenshots of the Windows version for the README, if wanted.

## Checked on Windows 11 Home, as a normal user

- Pester and the contract suite in both PowerShell versions, PSScriptAnalyzer, ruff, ESLint.
- The browser tests against the Windows server (`SA_SERVER=ps npx playwright test`; needs a
  `python3` on the path). What fails there needs macOS or Linux: `chmod` permissions, links made
  without administrator rights, names Windows doesn't allow, `/var/log`, `sleep` and `sh`.

## Checked on Ubuntu 26.04 (Python 3.14, not root)

- Unit tests (1089 run, 10 skipped) and the contract suite for the Python server (143 run, 8 skipped): no failures.
- Browser tests: 357 passed, 7 skipped, 1 failed: "copy, then paste in another folder and again
  with Keep both" in `files.spec.js`. It then passed 20 times out of 20, as it did on `main`, so it
  is a rare timing miss. If it comes back, look at Paste clicked before the other folder has opened.
- Not checked: macOS, and Python 3.9.
