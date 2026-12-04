"""Gitlink regression cases use only local trees; submodule objects need not exist."""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
from pathlib import Path

import pytest

from test_check_merge_integrity import ISOLATED, SCRIPT, Repo, files, levels


def staged_commit(repo: Repo, message: str) -> str:
    repo.git("commit", "-q", "--allow-empty", "-m", message)
    return repo.rev("HEAD")


def tree_commit(repo: Repo, tree: str, *parents: str) -> str:
    args = [arg for parent in parents for arg in ("-p", parent)]
    return repo.git("commit-tree", tree, *args, "-m", "fixture tree")


def set_entry(repo: Repo, mode: str, oid: str) -> None:
    repo.git("update-index", "--add", "--cacheinfo", f"{mode},{oid},component")


def gitlink_history(tmp_path: Path, present: bool = False) -> tuple[Repo, dict[str, str]]:
    repo = Repo(tmp_path / "gitlinks", branch="main")
    repo.write("seed.txt", "seed\n")
    seed = repo.commit("seed")
    second = staged_commit(repo, "second submodule object")
    old, new = (seed, second) if present else ("1" * 40, "2" * 40)
    set_entry(repo, "160000", old)
    base = staged_commit(repo, "base with gitlink")
    repo.git("checkout", "-q", "-b", "left")
    repo.write("left.txt", "left\n")
    repo.git("add", "left.txt")
    left = staged_commit(repo, "left changes an ordinary file")
    repo.git("checkout", "-q", "-b", "right", base)
    repo.write("right.txt", "right\n")
    repo.git("add", "right.txt")
    set_entry(repo, "160000", new)
    right = staged_commit(repo, "right updates the gitlink")
    auto = repo.git("merge-tree", "--write-tree", left, right).splitlines()[0]
    good = tree_commit(repo, auto, left, right)
    assert repo.git("remote") == ""
    return repo, dict(old=old, new=new, base=base, left=left, right=right, auto=auto, good=good)


def altered_merge(repo: Repo, refs: dict[str, str], mutation: str) -> str:
    repo.git("read-tree", refs["auto"])
    if mutation == "delete":
        repo.git("update-index", "--force-remove", "component")
    elif mutation == "blob":
        set_entry(repo, "100644", repo.rev(refs["base"] + ":seed.txt"))
    else:
        set_entry(repo, "160000", "3" * 40 if mutation == "replace" else refs["old"])
    return tree_commit(repo, repo.git("write-tree"), refs["left"], refs["right"])


@pytest.mark.parametrize("present", [False, True], ids=["absent-object", "present-object"])
def test_gitlink_update_and_preserving_merge_pass(tmp_path: Path, present: bool) -> None:
    repo, refs = gitlink_history(tmp_path, present)
    for source in (refs["right"], refs["good"]):
        code, report = repo.check(refs["left"], source, env={"GIT_NO_LAZY_FETCH": "1"})
        assert code == 0, report
        assert {level for values in levels(report).values() for level in values} == {"OK"}


@pytest.mark.parametrize("present", [False, True], ids=["absent-object", "present-object"])
@pytest.mark.parametrize("mutation", ["reset", "replace", "delete", "blob"])
def test_merge_losing_gitlink_identity_fails_b(tmp_path: Path, present: bool, mutation: str) -> None:
    repo, refs = gitlink_history(tmp_path, present)
    evil = altered_merge(repo, refs, mutation)
    code, report = repo.check(refs["left"], evil, env={"GIT_NO_LAZY_FETCH": "1"})
    assert code == 1, report
    assert files(report, "B") == {"component"}


def test_authored_gitlink_to_blob_transition_passes(tmp_path: Path) -> None:
    repo, refs = gitlink_history(tmp_path)
    repo.git("read-tree", refs["base"])
    set_entry(repo, "100644", repo.rev(refs["base"] + ":seed.txt"))
    source = tree_commit(repo, repo.git("write-tree"), refs["base"])
    code, report = repo.check(refs["left"], source, env={"GIT_NO_LAZY_FETCH": "1"})
    assert code == 0, report


@pytest.mark.parametrize("present", [False, True], ids=["absent-object", "present-object"])
def test_target_history_gitlink_loss_and_restoration(tmp_path: Path, present: bool) -> None:
    repo, refs = gitlink_history(tmp_path, present)
    evil = altered_merge(repo, refs, "reset")
    code, report = repo.check(evil, refs["right"], env={"GIT_NO_LAZY_FETCH": "1"})
    assert code == 1, report
    assert files(report, "E") == {"component"}
    # A source that never carried the lost pointer must not be blamed for it.
    code, report = repo.check(evil, refs["left"], env={"GIT_NO_LAZY_FETCH": "1"})
    assert code == 0, report
    assert levels(report)["E"] == {"OK"}
    restored = tree_commit(repo, refs["auto"], evil)
    code, report = repo.check(restored, refs["right"], env={"GIT_NO_LAZY_FETCH": "1"})
    assert code == 0, report
    assert levels(report)["E"] == {"OK"}


def test_target_history_text_loss_is_still_detected_after_source_chmod(tmp_path: Path) -> None:
    repo = Repo(tmp_path / "text-chmod", branch="main")
    repo.write("component", "base\n")
    base = repo.commit("base")
    repo.git("checkout", "-q", "-b", "left")
    repo.write("left.txt", "left\n")
    left = repo.commit("unrelated left work")
    repo.git("checkout", "-q", "-b", "right", base)
    repo.write("component", "base\nretained-line\n")
    right = repo.commit("source adds a line")
    auto = repo.git("merge-tree", "--write-tree", left, right).splitlines()[0]
    repo.git("read-tree", auto)
    set_entry(repo, "100644", repo.rev(base + ":component"))
    evil = tree_commit(repo, repo.git("write-tree"), left, right)
    repo.git("read-tree", right)
    set_entry(repo, "100755", repo.rev(right + ":component"))
    source = tree_commit(repo, repo.git("write-tree"), right)

    # The source still carries the line; Git applies only its later mode change.
    merged = repo.git("merge-tree", "--write-tree", evil, source).splitlines()[0]
    assert repo.git("show", source + ":component") == "base\nretained-line"
    assert repo.git("show", merged + ":component") == "base"
    assert repo.git("ls-tree", merged, "--", "component").startswith("100755 blob ")
    code, report = repo.check(evil, source, env={"GIT_NO_LAZY_FETCH": "1"})
    assert code == 1, report
    assert files(report, "E") == {"component"}

    # Restoring the line, independently of the executable bit, must clear E.
    restored = tree_commit(repo, auto, evil)
    code, report = repo.check(restored, source, env={"GIT_NO_LAZY_FETCH": "1"})
    assert code == 0, report
    assert levels(report)["E"] == {"OK"}


def test_deleting_an_unchanged_gitlink_is_also_a_d_failure(tmp_path: Path) -> None:
    repo, refs = gitlink_history(tmp_path)
    # Both parents retain the original pointer; only the merge deletes it.
    repo.git("read-tree", refs["right"])
    set_entry(repo, "160000", refs["old"])
    right = tree_commit(repo, repo.git("write-tree"), refs["base"])
    auto = repo.git("merge-tree", "--write-tree", refs["left"], right).splitlines()[0]
    evil = altered_merge(repo, {**refs, "right": right, "auto": auto}, "delete")
    code, report = repo.check(refs["left"], evil, env={"GIT_NO_LAZY_FETCH": "1"})
    assert code == 1, report
    assert files(report, "B") == files(report, "D") == {"component"}


@pytest.mark.parametrize("mode", ["100755", "120000", "160000"])
def test_mode_and_type_transitions_keep_full_identity(tmp_path: Path, mode: str) -> None:
    repo = Repo(tmp_path / "modes", branch="main")
    repo.write("component", "target\n")
    base = repo.commit("ordinary file")
    blob = repo.rev(base + ":component")
    repo.git("checkout", "-q", "-b", "left")
    repo.write("left.txt", "left\n")
    left = repo.commit("left work")
    repo.git("checkout", "-q", "-b", "right", base)
    set_entry(repo, mode, base if mode == "160000" else blob)
    right = staged_commit(repo, "authored mode or type transition")
    auto = repo.git("merge-tree", "--write-tree", left, right).splitlines()[0]
    good = tree_commit(repo, auto, left, right)
    assert repo.check(left, good, env={"GIT_NO_LAZY_FETCH": "1"})[0] == 0
    # Restore the ordinary-file identity inside the merge; text may be byte-identical.
    repo.git("read-tree", auto)
    set_entry(repo, "100644", blob)
    evil = tree_commit(repo, repo.git("write-tree"), left, right)
    code, report = repo.check(left, evil, env={"GIT_NO_LAZY_FETCH": "1"})
    assert code == 1, report
    assert files(report, "B") == files(report, "C") == {"component"}
    code, report = repo.check(evil, right, env={"GIT_NO_LAZY_FETCH": "1"})
    assert code == 1, report
    assert files(report, "E") == {"component"}


def test_missing_ordinary_blob_still_exits_2(tmp_path: Path) -> None:
    repo, refs = gitlink_history(tmp_path)
    repo.git("read-tree", refs["auto"])
    blob = repo.rev(refs["base"] + ":seed.txt")
    set_entry(repo, "100644", blob)
    evil = tree_commit(repo, repo.git("write-tree"), refs["left"], refs["right"])
    (repo.path / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
    result = subprocess.run([sys.executable, str(SCRIPT), refs["left"], evil, "--json"], cwd=repo.path,
                            text=True, capture_output=True,
                            env={**os.environ, **ISOLATED, "GIT_NO_LAZY_FETCH": "1"})
    assert result.returncode == 2
    assert result.stdout == ""
    assert blob in result.stderr


def test_unknown_tree_entry_kind_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPT.parents[1] / "lib"))
    git_layer = importlib.import_module("merge_integrity_git")
    git_layer.tree_index.cache_clear()
    monkeypatch.setattr(git_layer, "git_bytes", lambda *a, **k: (0, b"160000 blob " + b"1" * 40 + b"\tcomponent\0"))
    try:
        with pytest.raises(git_layer.GitError, match="unsupported tree entry"):
            git_layer.tree_index("unsupported-type-fixture")
    finally:
        git_layer.tree_index.cache_clear()
