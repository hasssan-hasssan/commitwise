import subprocess

import pytest

from commitwise.core.diff import DiffAnalyzer
from commitwise.core.git import GitClient
from commitwise.errors import (
    DiffTooLargeError,
    NoStagedChangesError,
    NotGitRepositoryError,
)


def run_git(path, *args):
    subprocess.run(
        ["git", *args],
        cwd=str(path),
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def make_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    run_git(repo, "init")
    run_git(repo, "config", "user.email", "test@example.com")
    run_git(repo, "config", "user.name", "CommitWise Tests")
    (repo / "sample.txt").write_text("initial\n", encoding="utf-8")
    run_git(repo, "add", "sample.txt")
    run_git(repo, "commit", "-m", "initial")
    return repo


def test_reads_staged_changes_only(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "sample.txt").write_text("staged change\n", encoding="utf-8")
    run_git(repo, "add", "sample.txt")
    (repo / "sample.txt").write_text("unstaged change\n", encoding="utf-8")

    result = GitClient(repo).get_staged_changes()

    assert result.files == ("sample.txt",)
    assert "staged change" in result.diff
    assert "unstaged change" not in result.diff


def test_no_staged_files_raises(tmp_path):
    repo = make_repo(tmp_path)

    with pytest.raises(NoStagedChangesError):
        GitClient(repo).get_staged_changes()


def test_non_repository_raises(tmp_path):
    with pytest.raises(NotGitRepositoryError):
        GitClient(tmp_path).get_staged_changes()


def test_diff_limit_is_enforced(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "sample.txt").write_text("a much larger staged change\n", encoding="utf-8")
    run_git(repo, "add", "sample.txt")

    analyzer = DiffAnalyzer(GitClient(repo), max_diff_size=1)

    with pytest.raises(DiffTooLargeError):
        analyzer.analyze()



def test_staged_diff_disables_textconv(monkeypatch):
    commands = []

    def fake_run_read_only(self, *args):
        commands.append(args)
        if args == ("rev-parse", "--show-toplevel"):
            return "/repo\n"
        if args == ("diff", "--cached", "--name-only", "-z"):
            return "sample.txt\0"
        return "diff --git a/sample.txt b/sample.txt\n"

    monkeypatch.setattr(GitClient, "_run_read_only", fake_run_read_only)

    GitClient().get_staged_changes()

    assert (
        "diff", "--cached", "--no-ext-diff", "--no-textconv",
        "--no-color", "--unified=3"
    ) in commands
