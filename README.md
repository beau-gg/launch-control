# 🚀 Launch Control

> [!WARNING]
> **This repository is a demo of [GitGuardian ggshield](https://github.com/GitGuardian/ggshield) protecting a CI pipeline from leaked secrets.**
>
> Secrets are leaked here **on purpose**, in pull requests that are blocked and never merged.
> Every credential you find in this repository, its pull requests or its history is a **demo value**:
> randomly generated, never used by any system, and it **grants access to nothing**.
> Each one is marked with a `DEMO VALUE` comment. There is nothing to report or revoke.

Launch Control turns a GitHub Actions pipeline into a rocket launch countdown. Every pull request becomes a mission with a codename (_Operation Sleepy Walrus_, _Operation Turbo Burrito_...) and its own mission patch. Each job is a station that has to call **GO**. The first station is **Range Safety**, played by GitGuardian. If someone tries to launch with secrets on board, Range Safety calls **NO-GO**, the launch is **SCRUBBED**, and nothing gets built, deployed or merged.

It's the sequel to [Skycast](../skycast), which shows ggshield's local git hooks. Local hooks are a seatbelt the developer can unbuckle (`--no-verify`, a laptop without the hook, an edit in the browser). Launch Control is the part nobody can skip: the pipeline.

## The countdown

| T-minus | Job | What it does |
|---|---|---|
| T-3 | **Range Safety (GitGuardian)** | `ggshield` scans **every new commit** for secrets |
| T-2 | **Systems Check (tests)** | Unit tests (only if Range Safety is GO) |
| T-1 | **Liftoff (build)** | Builds the mission web page (only if tests are GO) |
| 0 | **Liftoff (deploy to Pages)** | Publishes the page, on `main` only |
| | **Mission Status** | Always runs and writes the **LIFTOFF** / **SCRUBBED** board to the run summary |

A branch ruleset makes **Range Safety (GitGuardian)** a required check on `main`, so a pull request that leaks a secret **cannot be merged**. The ruleset has no bypass list, so that applies to you as the owner too.

---

## One-time setup

You need: [GitHub CLI](https://cli.github.com/) (`gh`) logged in, `ggshield` logged in (`ggshield auth login`), and Python 3.10+.

### 1. Create the repository

```bash
cd ~/thelab/gh/launch-control
git init -b main
git add .
git commit -m "Launch Control: initial commit"     # your global ggshield hooks scan it: clean
gh repo create launch-control --public --source=. --push
```

**Why public:** GitHub Actions on standard GitHub-hosted runners is free and unlimited for public repositories, and branch rulesets (needed to block the merge) are only free on public repositories. Nothing in this repo is sensitive.

The first push runs the pipeline on `main`. It needs the API key from step 2, so expect that first Range Safety run to fail. Re-run it after step 2.

### 2. Give the pipeline a GitGuardian API key

Create a **service account** in your GitGuardian workspace (API → Service accounts; Growth and Enterprise plans) or a **personal access token** (Free plan), with the **`scan`** scope. Then:

```bash
gh secret set GITGUARDIAN_API_KEY      # prompts for the value, so it never lands in your shell history
```

### 3. Turn on GitHub Pages

```bash
gh api -X POST "repos/{owner}/{repo}/pages" -f build_type=workflow
```

(Or: Settings → Pages → Source: **GitHub Actions**.) Then re-run the workflow on `main`: `gh run rerun --failed` or Actions → the run → **Re-run all jobs**. When it's green you have a live mission page. `gh api "repos/{owner}/{repo}/pages" --jq .html_url` prints its URL.

### 4. Make Range Safety a required check

Do this **after** one successful run, so GitHub knows the check name:

```bash
gh api -X POST "repos/{owner}/{repo}/rulesets" --input scripts/ruleset-protect-main.json
```

This protects `main`: changes must come through a pull request, and **Range Safety (GitGuardian)** must pass. Check it under Settings → Rules → Rulesets.

---

## Before every demo: pre-flight

```bash
scripts/preflight-scan.sh
```

It generates a fresh set of launch codes in a temporary folder (never in the repo), scans them with your local ggshield, and should end with **🟢 PRE-FLIGHT GO**. CI uses the same GitGuardian API, so if pre-flight passes, Range Safety will catch the same secrets in the pipeline.

Have these tabs open: the repo's **Pull requests**, its **Actions**, and the **mission page**.

---

## Demo runbook

### Beat 1: A clean launch

Ask the audience for a crew member name.

```bash
git switch main && git pull
git switch -c mission/new-crew
# add a line to launch_control/crew.py, e.g. "Payload Specialist: Dana"
git commit -am "Add Dana to the crew"
git push -u origin HEAD
gh pr create --fill
```

Show the PR checks going green, the **🚀 LIFTOFF** board in the run summary, then merge. The deploy job publishes the page: new mission name, new patch, Dana on the crew list.

**Talking point:** that's what the pipeline looks like when everything is right. Range Safety took seconds and nobody noticed it.

### Beat 2: The unbuckled seatbelt

A developer is in a hurry and drops credentials into the code.

```bash
git switch main && git pull
git switch -c mission/hotfix
# add another crew member in launch_control/crew.py (so the PR has a real change)
scripts/make-launch-codes.sh                       # writes launch_control/launch_codes.py
git add -A
git commit -m "Hotfix: crew update + launch config"
```

Your local **pre-commit hook blocks it**. That's Skycast's story. Now play the developer who skips it:

```bash
git commit --no-verify -m "Hotfix: crew update + launch config"
git push --no-verify -u origin HEAD
gh pr create --fill
```

Show:
- **Range Safety (GitGuardian)** fails. Open its log: ggshield names the secret type, the file, the commit and the line, with the value partly hidden.
- Systems Check and Liftoff are **skipped**: nothing was built, nothing was deployed.
- **Mission Status** shows **🛑 SCRUBBED**.
- The PR's **merge is blocked** by the required check.

**Talking point:** local hooks are the seatbelt, CI is the airbag. You need both, because people can unbuckle a seatbelt.

### Beat 3: No laptop at all

Generate a line to paste:

```bash
scripts/make-launch-codes.sh --print
```

In the browser: open `launch_control/crew.py` on GitHub → ✏️ **Edit** → paste the two lines at the bottom → **Commit changes** → **Create a new branch for this commit and start a pull request**.

Range Safety calls **NO-GO** on that PR too.

**Talking point:** no laptop, no IDE, no git hook was involved. Edits in the web UI, from bots, from AI coding agents or from a CI job that commits all arrive through the repository, and the pipeline is where they get checked.

### Beat 4: "I'll just delete it"

Back on the Beat 2 branch, the developer removes the file:

```bash
git switch mission/hotfix
git rm launch_control/launch_codes.py
git commit --no-verify -m "Remove launch config"
git push --no-verify
```

The file is gone from the branch, but **Range Safety still calls NO-GO**.

**Talking point:** Range Safety scans every commit in the pull request, not just the final state. The secret is still in the history and anyone can check out the earlier commit. On GitHub, a pull request's commits stay reachable even after the branch is deleted. Once a secret has been pushed, deleting it doesn't un-leak it. **Revoke and rotate** it.

### Beat 5: Doing it right

1. **Rotate:** in real life, revoke the credential at its source and issue a new one. Here there's nothing to revoke: the codes were never valid anywhere.
2. **Rewrite the branch** so the leaking commit no longer exists:

```bash
git reset --soft origin/main          # keep the changes, drop the commits
git status                            # only crew.py is left: the codes were added then removed
git commit -m "Add crew member"       # hooks run normally and pass
git push --force-with-lease           # the pre-push hook scans: clean
```

Range Safety calls **GO**, the countdown completes, merge, **🚀 LIFTOFF**.

**Talking point:** rewriting history is cleanup. Rotation is what actually closes the hole. And the cheapest fix of all is the one from Skycast: catch it before the commit.

---

## How Range Safety decides what to scan

ggshield doesn't rescan the whole repository on every run. It scans the commits that are **new**:

- **Pull request:** every commit between the target branch and the PR head. That's why Beat 4 still fails.
- **Push to `main`:** every commit between `GITHUB_PUSH_BASE_SHA` and the pushed commit.

The workflow sets `GITHUB_PUSH_BASE_SHA` to `github.event.before` (the commit `main` pointed at before the push), so a multi-commit push is scanned commit by commit. The published template uses `github.event.base`, which a push event doesn't provide. ggshield then falls back to scanning only the last commit. The checkout also uses `fetch-depth: 0`, because ggshield needs git history to walk that range.

## Resetting after a demo

```bash
gh pr list
gh pr close <number> --delete-branch      # for each leak PR
git switch main && git pull
git branch -D mission/hotfix              # and any other local demo branches
```

Generate new codes for every demo: `make-launch-codes.sh` creates a fresh random set each time.

## Things worth knowing

- **Why not a fake AWS or Stripe key?** On GitGuardian SaaS, ggshield and API scans drop secrets that GitGuardian **checked and found invalid**, so revoked keys and placeholders don't block developers. A fake vendor key gets checked, comes back invalid, and Range Safety would call GO. The demo uses secrets GitGuardian can't check (a random token and a fresh SSH private key). Those still block. See [Skip invalid secrets in ggshield and API scans](https://docs.gitguardian.com/secrets-detection/customize-detection/validity-checks#skip-invalid-secrets-in-ggshield-and-api-scans).
- **Keep "test", "fake", "dummy" and "example" out of secret file paths, variable names and values.** GitGuardian treats those as signs of test data. The disclaimer belongs in a comment on its own line, as `make-launch-codes.sh` does.
- **The CI scan doesn't create incidents in the GitGuardian dashboard.** The scan API is stateless. To show incidents too, connect the repo through GitGuardian's GitHub integration.
- **Pull requests from forks** don't receive repository secrets, so Range Safety fails there with an authentication error: it fails closed.
- **Public repo, public leaks:** other secret scanners, including GitHub's and GitGuardian's own public monitoring, may notice the demo codes in closed pull requests. That's expected and harmless: they unlock nothing.

## Run it locally

```bash
python3 -m launch_control mission                 # this commit's mission name
python3 -m launch_control site --out _site        # build the page, then open _site/index.html
python3 -m pip install pytest && python3 -m pytest -q
```

No third-party dependencies. Python standard library only.
