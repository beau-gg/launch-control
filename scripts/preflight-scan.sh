#!/usr/bin/env bash
# Pre-flight check: proves ggshield detects the demo launch codes BEFORE you go live.
#
# It generates a fresh set of launch codes in a temporary folder (outside the repo),
# scans that folder with your local ggshield, and reports what was found. Nothing is
# committed or pushed. Run it before each demo: the CI job uses the same GitGuardian
# API, so if this passes, Range Safety will call NO-GO on the same kind of secret.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
command -v ggshield >/dev/null || { echo "ggshield is not installed (brew install ggshield)"; exit 2; }

# Same rule as make-launch-codes.sh: a fixed scratch folder under ~/thelab/tmp, deleted
# only when the pre-flight passes. If it is still there, a run failed: look inside.
SCRATCH_ROOT="${LAUNCH_SCRATCH_ROOT:-$HOME/thelab/tmp}"
WORK="$SCRATCH_ROOT/ci-demo-preflight-scratch"
if [[ -e "$WORK" ]]; then
  echo "⚠️  $WORK already exists: an earlier pre-flight did not finish cleanly." >&2
  echo "   Look inside (result.json and stderr.txt explain what happened), delete it, then run again." >&2
  exit 1
fi
mkdir -p "$WORK/pad"
"$ROOT/scripts/make-launch-codes.sh" "$WORK/pad" >/dev/null

echo "🛰️  Scanning a fresh set of launch codes with ggshield $(ggshield --version | awk '{print $NF}')..."
# Run ggshield from inside the temp folder: ggshield writes a .cache_ggshield file in the
# current directory, and it belongs in the throwaway folder, not in the repo.
set +e
(cd "$WORK" && ggshield secret scan path -r -y --json pad > result.json 2> stderr.txt)
rc=$?
set -e

case $rc in
  1) ;;  # found secrets: what we want
  0) echo "❌ NO DETECTION. ggshield found nothing, so Range Safety would call GO on a leak."
     echo "   Check that you are logged in to the right workspace: ggshield api-status"; exit 1 ;;
  3) echo "❌ ggshield could not authenticate. Run: ggshield auth login"; cat "$WORK/stderr.txt"; exit 1 ;;
  *) echo "❌ ggshield exited with code $rc"; cat "$WORK/stderr.txt"; exit 1 ;;
esac

python3 - "$WORK/result.json" <<'EOF'
import json, sys
data = json.load(open(sys.argv[1]))

def results(node):
    yield from node.get("entities_with_incidents", [])
    for sub in node.get("scans", []):
        yield from results(sub)

found = [(inc["type"], inc.get("validity") or "unknown")
         for res in results(data) for inc in res["incidents"]]
for detector, validity in found:
    print(f"   ✅ detected: {detector}  (validity: {validity})")
expected = 2
if len(found) >= expected:
    print(f"🟢 PRE-FLIGHT GO: {len(found)} of {expected} planted secrets detected. Range Safety will call NO-GO on a leak.")
else:
    print(f"🟠 PARTIAL: {len(found)} of {expected} planted secrets detected. The demo still works, but note which detector was missed before you go live.")
    sys.exit(1)
EOF

rm -rf "$WORK"
