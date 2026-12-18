from types import SimpleNamespace

from commitwise.core.diff import DiffAnalyzer


class FakeGit:
    def get_staged_changes(self):
        return SimpleNamespace(
            files=("src/app.py", "README.md"),
            diff=("diff --git a/src/app.py b/src/app.py\n--- a/src/app.py\n+++ b/src/app.py\n@@ -1 +1,2 @@\n-old\n+new\n+extra\n"
                  "diff --git a/README.md b/README.md\n--- a/README.md\n+++ b/README.md\n@@ -1 +1 @@\n-old docs\n+new docs\n"),
        )


def test_diff_analysis_reports_file_count_line_stats_and_size():
    result = DiffAnalyzer(FakeGit(), 50000).analyze()
    assert result.files == ("src/app.py", "README.md")
    assert result.additions == 3
    assert result.deletions == 2
    assert result.size_bytes == len(result.diff.encode("utf-8"))
    assert result.binary is False


def test_diff_analysis_marks_binary_content():
    git = FakeGit()
    git.get_staged_changes = lambda: SimpleNamespace(
        files=("image.png",),
        diff="diff --git a/image.png b/image.png\nBinary files a/image.png and b/image.png differ\n",
    )
    result = DiffAnalyzer(git, 50000).analyze()
    assert result.binary is True
    assert result.additions == 0
    assert result.deletions == 0
