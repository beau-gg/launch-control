import xml.etree.ElementTree as ET

from launch_control.board import overall, render_site, summary_markdown
from launch_control.mission import mission_for
from launch_control.patch import render_patch

SHA = "3f9c2b1a7d4e5f60718293a4b5c6d7e8f9012345"
ALL_GO = {"range_safety": "success", "systems_check": "success", "liftoff": "success"}


def test_same_commit_same_mission():
    assert mission_for(SHA) == mission_for(SHA)
    assert mission_for(SHA).name.startswith("Operation ")


def test_different_commits_usually_differ():
    names = {mission_for(f"{i:040x}").name for i in range(50)}
    assert len(names) > 25


def test_patch_is_valid_svg():
    root = ET.fromstring(render_patch(mission_for(SHA)))
    assert root.tag.endswith("svg")


def test_verdicts():
    assert overall(ALL_GO) == "LIFTOFF"
    assert overall({**ALL_GO, "range_safety": "failure", "systems_check": "skipped", "liftoff": "skipped"}) == "SCRUBBED"
    assert overall({**ALL_GO, "systems_check": "failure", "liftoff": "skipped"}) == "HOLD"


def test_scrubbed_board_explains_why():
    md = summary_markdown(mission_for(SHA), {"range_safety": "failure", "systems_check": "skipped", "liftoff": "skipped"})
    assert "SCRUBBED" in md and "NO-GO" in md and "Range Safety (GitGuardian)" in md


def test_site_builds(tmp_path):
    index = render_site(mission_for(SHA), tmp_path)
    assert index.exists() and (tmp_path / "patch.svg").exists()
    assert "RANGE SAFETY: GO" in index.read_text()


def test_pull_request_all_go_is_cleared_not_liftoff():
    md = summary_markdown(mission_for(SHA), ALL_GO, event="pull_request")
    assert "CLEARED FOR LAUNCH" in md and "LIFTOFF" not in md.splitlines()[0]


def test_push_all_go_is_liftoff():
    assert summary_markdown(mission_for(SHA), ALL_GO, event="push").startswith("# 🚀 LIFTOFF")
