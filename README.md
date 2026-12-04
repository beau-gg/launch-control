# 🚀 Launch Control

> [!WARNING]
> **This repository is a demo of [GitGuardian ggshield](https://github.com/GitGuardian/ggshield) protecting a CI pipeline from leaked secrets.**
>
> Secrets are leaked here **on purpose**, in pull requests that are blocked and never merged.
> Every credential you find in this repository, its pull requests or its history is a **demo value**:
> randomly generated, never used by any system, and it **grants access to nothing**.
> Each one is marked with a `DEMO VALUE` comment. There is nothing to report or revoke.

Launch Control runs a GitHub Actions pipeline as a rocket launch countdown. Each commit gets a mission codename and a mission patch. Each job is a station that must call **GO**, and the first station, **Range Safety**, is a GitGuardian ggshield secret scan. If it finds a secret, the launch is **SCRUBBED**: nothing is built, deployed or merged.

## The pipeline

| Order | Job | What it does | Runs on |
|---|---|---|---|
| 1 | **Range Safety (GitGuardian)** | `ggshield secret scan ci` on every new commit | PRs and pushes to `main` |
| 2 | **Systems Check (tests)** | Unit tests, only if Range Safety is GO | PRs and pushes to `main` |
| 3 | **Liftoff (build)** | Builds the mission page, only if tests are GO | PRs and pushes to `main` |
| 4 | **Liftoff (deploy to Pages)** | Publishes the mission page | Pushes to `main` only (after a merge) |
| | **Mission Status** | Always runs and writes the board to the run summary | PRs and pushes to `main` |

Mission Status shows one of:

| Board | Meaning |
|---|---|
| 🟢 **CLEARED FOR LAUNCH** | PR: every job is GO. Merge to deploy. |
| 🚀 **LIFTOFF** | `main`: every job is GO and the page is deploying |
| 🛑 **SCRUBBED** | Range Safety called NO-GO. Later jobs were skipped. |
| ⏸️ **HOLD** | Range Safety is GO but another job failed |

A branch ruleset makes **Range Safety (GitGuardian)** a required check on `main`, and changes to `main` must come through a pull request. That applies to the repository owner too.

---

## Requirements

- [GitHub CLI](https://cli.github.com/) (`gh`), logged in
- [ggshield](https://github.com/GitGuardian/ggshield), logged in (`ggshield auth login`)
- ggshield git hooks installed globally, for the local-hook scenarios:

  ```bash
  ggshield install -m global -t pre-commit
  ggshield install -m global -t pre-push
  ```

- Python 3.10+, `openssl` and `ssh-keygen` (all standard on macOS)
- A folder for scratch files: `~/thelab/tmp` by default. Override it with `LAUNCH_SCRATCH_ROOT`.

---

## One-time setup

### 1. Create the repository

```bash
cd launch-control
git init -b main
git add .
git commit -m "Launch Control: initial commit"
gh repo create launch-control --public --source=. --push
```

The first pipeline run fails at Range Safety until step 2 is done.

### 2. Add a GitGuardian API key

Create a **service account** in your GitGuardian workspace (API → Service accounts) or a **personal access token**, with the **`scan`** scope. Then:

```bash
gh secret set GITGUARDIAN_API_KEY      # prompts for the value
```

To rotate it: create a new token, run `gh secret set GITGUARDIAN_API_KEY` again, re-run a pipeline to confirm, then revoke the old token in GitGuardian.

### 3. Turn on GitHub Pages

```bash
gh api -X POST "repos/{owner}/{repo}/pages" -f build_type=workflow
```

Or: Settings → Pages → Source: **GitHub Actions**. Then re-run the failed run on `main` (Actions → the run → **Re-run all jobs**). The page URL:

```bash
gh api "repos/{owner}/{repo}/pages" --jq .html_url
```

### 4. Protect `main`

After one successful run, so GitHub knows the check name:

```bash
gh api -X POST "repos/{owner}/{repo}/rulesets" --input scripts/ruleset-protect-main.json
gh repo edit --delete-branch-on-merge
```

| Rule | Effect |
|---|---|
| Block deletion | `main` can't be deleted |
| Block force pushes | `main` history can't be rewritten |
| Require a pull request (0 approvals) | Every change to `main` goes through a PR |
| Require status check **Range Safety (GitGuardian)** | The PR can't merge unless Range Safety passes |

`--delete-branch-on-merge` makes GitHub delete a PR's branch when it merges.

> If you rename the Range Safety job in the workflow, update the ruleset too, or PRs will wait forever for a check that never reports.

---

## Before each run: pre-flight

```bash
git switch main && git pull
scripts/preflight-scan.sh
```

Expected: **🟢 PRE-FLIGHT GO: 2 of 2 planted secrets detected** (OpenSSH Private Key and Generic High Entropy Secret).

Pre-flight generates fresh launch codes in `~/thelab/tmp/ci-demo-preflight-scratch` and scans them with your local ggshield. Nothing is committed. The folder is deleted when pre-flight passes. If it's still there, the run failed: read `result.json` and `stderr.txt` inside it, delete the folder, and try again.

---

## The scenarios

Start every scenario from an up-to-date `main`. Create the branch **before** editing anything.

### Scenario 1: Clean launch

```bash
git switch -c mission/new-crew
# edit launch_control/crew.py: add a crew member
git commit -am "Add a crew member"
git push -u origin HEAD
gh pr create --fill
```

| Step | Expected |
|---|---|
| `git commit` | pre-commit hook: "No secrets have been found". Commit created. |
| `git push` | pre-push hook: "No secrets have been found". Branch pushed. |
| PR pipeline | All jobs GO. Board: 🟢 **CLEARED FOR LAUNCH**. Deploy skipped. |
| Merge the PR | Pipeline on `main`: 🚀 **LIFTOFF**. The deploy job publishes the page with the new crew member and a new mission name. Pages can take a few minutes to refresh. |

```bash
git switch main && git pull
```

### Scenario 2: Skipping the local hooks

```bash
git switch -c mission/hotfix
# edit launch_control/crew.py: add a crew member
scripts/make-launch-codes.sh               # writes launch_control/launch_codes.py
cat launch_control/launch_codes.py
git add -A
git commit -m "Hotfix: crew update + launch config"
```

Expected: pre-commit reports **2 secrets detected** and blocks the commit.

```bash
git commit --no-verify -m "Hotfix: crew update + launch config"
git push -u origin HEAD
```

Expected: the commit is created, then pre-push reports **2 secrets detected** and blocks the push. `git ls-remote origin mission/hotfix` prints nothing.

```bash
git push --no-verify -u origin HEAD
gh pr create --fill
```

Expected:
- **Range Safety (GitGuardian)** fails. Its log lists each secret: detector, file, commit and line.
- Systems Check and Liftoff are skipped.
- Board: 🛑 **SCRUBBED**.
- The PR can't be merged.

**Leave this PR open** for Scenarios 5 and 6.

### Scenario 3: Deleted before pushing

```bash
git switch main
git switch -c mission/quickfix
scripts/make-launch-codes.sh
git add -A
git commit --no-verify -m "add launch config"
git rm launch_control/launch_codes.py
git commit -m "remove launch config"
git push -u origin HEAD
```

| Step | Expected |
|---|---|
| `git commit` (the deletion) | Allowed. pre-commit reports "0 secrets detected, 2 secrets ignored": the secrets are only in removed lines. |
| `git push` | **Blocked.** pre-push scans both unpushed commits and finds the secrets in the first one. |

Clean up. Nothing reached GitHub:

```bash
git switch main
git branch -D mission/quickfix
```

### Scenario 4: Commit from the browser

```bash
scripts/make-launch-codes.sh --print
```

On GitHub: open `launch_control/crew.py` → ✏️ **Edit** → paste the two printed lines at the end → **Commit changes** → **Create a new branch for this commit and start a pull request**.

Expected: no local hooks run, and **Range Safety calls NO-GO** on the new PR.

### Scenario 5: Deleting a pushed secret

```bash
git switch mission/hotfix
git rm launch_control/launch_codes.py
git commit -m "Remove launch config"
git push
```

| Step | Expected |
|---|---|
| `git commit` | Allowed ("2 secrets ignored": removed lines only) |
| `git push` | Allowed. Only the deletion commit is new to GitHub. |
| PR pipeline | Runs again and **still fails**. Range Safety scans every commit in the PR, including the one that added the secrets. |

### Scenario 6: Rewriting the branch

```bash
git reset --soft origin/main
git status                                 # only crew.py is staged
git commit -m "Add crew member"
git switch -c mission/hotfix-clean
git push -u origin HEAD
gh pr create --fill
```

Expected: hooks pass, all jobs GO, 🟢 **CLEARED FOR LAUNCH**. Merge it, then close the old PR:

```bash
git switch main && git pull
gh pr close mission/hotfix --delete-branch   # deletes the branch on GitHub and locally
```

> Push the rewritten commit to a **new** branch. A force-push to `mission/hotfix` makes pre-push scan the commits being replaced as well, and it blocks the push.

Closing the PR doesn't remove its commits from GitHub. They stay readable through the PR's ref:

```bash
git fetch origin refs/pull/<number>/head
git log --oneline FETCH_HEAD
```

### Scenario 7 (optional): An ignore file in the pull request

```bash
git switch -c experiment/ignore
scripts/make-launch-codes.sh
git add -A
git commit -m "launch config"              # blocked: 2 secrets detected
ggshield secret ignore --last-found         # writes .gitguardian.yaml
cat .gitguardian.yaml
git add -A
git commit -m "launch config"
git push -u origin HEAD
gh pr create --fill
```

| Check | Expected |
|---|---|
| pre-commit and pre-push | Pass: "2 secrets ignored" |
| **Range Safety (GitGuardian)** | **GO**: ggshield in CI reads the `.gitguardian.yaml` committed in the PR |
| **GitGuardian Security Checks** (only if the GitGuardian GitHub App is installed on the repo) | **Fails**, and the bot comments on the PR. The App doesn't read the repo's `.gitguardian.yaml`. |

**Do not merge.**

```bash
git switch main
gh pr close experiment/ignore --delete-branch
```

---

## Cleanup

```bash
gh pr list                                  # close any leftover demo PRs:
gh pr close <number> --delete-branch
git switch main && git pull
git branch                                  # delete leftover local branches with git branch -D
ls ~/thelab/tmp                             # should be empty
```

---

## Reference

### What Range Safety scans

| Event | Commits scanned | Log lines |
|---|---|---|
| Pull request | From the target branch up to the PR's test merge commit: every commit in the PR | `Identified target branch as main` |
| Push to `main` | From `github.event.before` (where `main` was) to the new commit: every pushed commit | `Identified previous commit or commit range as <sha>` |

The workflow passes `github.event.before` as `GITHUB_PUSH_BASE_SHA`. Checkout uses `fetch-depth: 0` so ggshield can walk the history.

### What the local hooks scan

| Hook | Runs on | Scans | Skipped by |
|---|---|---|---|
| pre-commit | `git commit` | The staged changes | `git commit --no-verify` |
| pre-push | `git push` | Commits the remote doesn't have yet (last 50 for a new branch) | `git push --no-verify` |

Secrets that appear only in removed lines are reported as ignored ("Secret was not added in commit") and don't block.

### Scripts

| Script | What it does |
|---|---|
| `scripts/make-launch-codes.sh` | Writes `launch_control/launch_codes.py` with a random token (`openssl rand`) and a new ed25519 key (`ssh-keygen`). The key is generated in `~/thelab/tmp/ci-demo-keygen-scratch`, which is deleted on success. |
| `scripts/make-launch-codes.sh DIR` | Same, written under `DIR` instead of the repo |
| `scripts/make-launch-codes.sh --print` | Prints a token line to paste in the GitHub web editor |
| `scripts/preflight-scan.sh` | Generates codes outside the repo and checks that ggshield detects them |
| `scripts/ruleset-protect-main.json` | The ruleset from setup step 4 |

### Notes

- Pull requests from forks don't receive repository secrets, so Range Safety fails with an authentication error there.
- The demo uses secrets GitGuardian can't validate (a random token and a new SSH key). On GitGuardian SaaS, scans drop secrets whose validity check returns invalid, so a fake vendor key would not block. See [Skip invalid secrets in ggshield and API scans](https://docs.gitguardian.com/secrets-detection/customize-detection/validity-checks#skip-invalid-secrets-in-ggshield-and-api-scans).
- Keep "test", "fake", "dummy" and "example" out of secret values, variable names and file paths. GitGuardian treats them as signs of test data.

## Run it locally

```bash
python3 -m launch_control mission                 # this commit's mission name
python3 -m launch_control site --out _site        # build the page, then open _site/index.html
python3 -m pip install pytest && python3 -m pytest -q
```

Python standard library only.
