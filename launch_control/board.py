"""Mission status board (GitHub job summary) and the launch web page."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from html import escape
from pathlib import Path

from .crew import CREW
from .mission import Mission
from .patch import render_patch

# (key, label shown on the board, what it does)
STAGES = [
    ("range_safety", "Range Safety", "GitGuardian ggshield scans every new commit for secrets"),
    ("systems_check", "Systems Check", "Unit tests"),
    ("liftoff", "Liftoff", "Build the mission page (deployed to GitHub Pages after merge to main)"),
]

# GitHub job results -> launch-speak.
CALLS = {
    "success": ("🟢", "GO"),
    "failure": ("🔴", "NO-GO"),
    "skipped": ("⚪", "STANDING DOWN"),
    "cancelled": ("🟠", "ABORTED"),
}


def call_for(result: str) -> tuple[str, str]:
    return CALLS.get(result, ("⚪", result.upper() or "UNKNOWN"))


def overall(results: dict[str, str]) -> str:
    """LIFTOFF only when every stage is GO; SCRUBBED if range safety said NO-GO."""
    if all(results.get(k) == "success" for k, _, _ in STAGES):
        return "LIFTOFF"
    if results.get("range_safety") == "failure":
        return "SCRUBBED"
    return "HOLD"


def summary_markdown(mission: Mission, results: dict[str, str], event: str | None = None) -> str:
    """event: the GitHub event name. Defaults to GITHUB_EVENT_NAME (set by GitHub Actions)."""
    if event is None:
        event = os.environ.get("GITHUB_EVENT_NAME", "")
    verdict = overall(results)
    # On a pull request nothing is deployed yet, so an all-GO run is "cleared", not "liftoff".
    cleared = verdict == "LIFTOFF" and event == "pull_request"
    headline = {
        "LIFTOFF": "# 🚀 LIFTOFF — {name}",
        "SCRUBBED": "# 🛑 SCRUBBED — {name}",
        "HOLD": "# ⏸️ HOLD — {name}",
    }[verdict]
    if cleared:
        headline = "# 🟢 CLEARED FOR LAUNCH — {name}"
    headline = headline.format(name=mission.name)

    lines = [headline, "", f"**Mission** `{mission.callsign}` · **commit** `{mission.short_seed}`", ""]
    lines += ["| T-minus | Station | Call | Job |", "|---|---|---|---|"]
    for i, (key, label, what) in enumerate(STAGES):
        icon, call = call_for(results.get(key, ""))
        lines.append(f"| T-{len(STAGES) - i} | **{label}** | {icon} {call} | {what} |")
    lines.append("")

    if verdict == "SCRUBBED":
        lines += [
            "> **Range Safety called NO-GO.** Nothing was built or deployed.",
            "> Open the **Range Safety (GitGuardian)** job log: ggshield lists each secret it found,",
            "> with its type, file, commit and line. If the log shows an authentication or API error",
            "> instead, the scan could not run, and the pipeline failed closed.",
            ">",
            "> Removing the secret in a new commit is not enough: it is still in the git history,",
            "> and Range Safety scans every commit in the pull request. Rotate the secret, then",
            "> rewrite the branch so the leaking commit is gone.",
        ]
    elif cleared:
        lines.append("> Every station is GO. Merge the pull request to launch: the deploy to GitHub Pages runs on main.")
    elif verdict == "LIFTOFF":
        lines.append("> Every station is GO. No secrets left the pad. 🧑‍🚀")
    else:
        lines.append("> Range Safety passed, but another station is not GO. Check the failing job.")
    lines += ["", "<sub>Launch Control is a GitGuardian ggshield CI demo. Any credentials in this repo are demo values that grant access to nothing.</sub>"]
    return "\n".join(lines) + "\n"


def render_site(mission: Mission, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "patch.svg").write_text(render_patch(mission))
    bg, ring, accent = mission.palette
    launched = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    commit_link = (
        f'<a href="https://github.com/{escape(repo)}/commit/{escape(mission.seed)}">{escape(mission.short_seed)}</a>'
        if repo else escape(mission.short_seed)
    )
    crew = "".join(f"<li>{escape(c)}</li>" for c in CREW)
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Launch Control · {escape(mission.name)}</title>
<style>
  :root {{ --bg: {bg}; --ring: {ring}; --accent: {accent}; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; min-height: 100vh; font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
         background: radial-gradient(circle at 50% 20%, color-mix(in srgb, var(--bg) 70%, #fff 8%), #05070d 75%);
         color: #f4f4f4; display: grid; place-items: center; padding: 2rem; }}
  main {{ max-width: 720px; width: 100%; text-align: center; }}
  .count {{ font: 700 1rem ui-monospace, monospace; letter-spacing: .3em; color: var(--ring); height: 1.5rem; }}
  .count span {{ position: absolute; opacity: 0; transform: translateX(-50%); animation: tick 1s forwards; }}
  {''.join(f'.count span:nth-child({i + 1}) {{ animation-delay: {i}s; }}' for i in range(6))}
  .count span:last-child {{ animation: hold 1s 5s forwards; }}
  @keyframes tick {{ 0% {{ opacity: 0; }} 20%, 80% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}
  @keyframes hold {{ to {{ opacity: 1; }} }}
  .patch {{ width: min(340px, 80vw); margin: 1.5rem auto; animation: launch 1.2s 5s ease-out both; }}
  @keyframes launch {{ from {{ transform: translateY(40px) scale(.9); opacity: .2; }} to {{ transform: none; opacity: 1; }} }}
  h1 {{ margin: .2rem 0; font-size: clamp(1.6rem, 4vw, 2.4rem); }}
  .meta {{ color: #b8c2d6; font-family: ui-monospace, monospace; }}
  .meta a {{ color: var(--ring); }}
  .card {{ margin: 1.5rem auto 0; padding: 1rem 1.5rem; border: 1px solid #ffffff22; border-radius: 14px;
          background: #ffffff0a; text-align: left; max-width: 460px; }}
  .card h2 {{ margin: 0 0 .5rem; font-size: 1rem; letter-spacing: .15em; text-transform: uppercase; color: var(--ring); }}
  ul {{ margin: 0; padding-left: 1.2rem; line-height: 1.7; }}
  .safe {{ display: inline-block; margin-top: 1rem; padding: .35rem .9rem; border-radius: 999px;
          background: #1f8f4e; font-weight: 700; letter-spacing: .08em; }}
  footer {{ margin-top: 2rem; font-size: .8rem; color: #8a94a8; }}
</style>
</head>
<body>
<main>
  <div class="count" aria-hidden="true"><span>T-5</span><span>T-4</span><span>T-3</span><span>T-2</span><span>T-1</span><span>LIFTOFF</span></div>
  <img class="patch" src="patch.svg" alt="Mission patch for {escape(mission.name)}">
  <h1>{escape(mission.name)}</h1>
  <div class="meta">{escape(mission.callsign)} · commit {commit_link} · launched {launched}</div>
  <div class="safe">✅ RANGE SAFETY: GO — no secrets detected</div>
  <section class="card"><h2>Flight crew</h2><ul>{crew}</ul></section>
  <footer>Every mission on this page passed GitGuardian Range Safety before it was allowed to launch.<br>
  Launch Control is a demo of GitGuardian ggshield in GitHub Actions. Any credentials in its repository are demo values that grant access to nothing.</footer>
</main>
</body>
</html>
"""
    index = out_dir / "index.html"
    index.write_text(html)
    return index
