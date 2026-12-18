import pytest

from commitwise.core.secret_detection import SecretScanner
from commitwise.errors import SecretScanError


def diff_for(line):
    return (
        "diff --git a/config.py b/config.py\n"
        "--- a/config.py\n+++ b/config.py\n"
        "@@ -1,0 +2,1 @@\n+" + line + "\n"
    )


def test_detects_aws_key():
    marker = "AK" + "IA" + "1234567890ABCDEF"
    assert SecretScanner().scan(diff_for('AWS_ACCESS_KEY_ID = "' + marker + '"'))[0].category == "AWS access key"


def test_detects_github_token():
    marker = "gh" + "p_" + ("a" * 32)
    assert SecretScanner().scan(diff_for('TOKEN = "' + marker + '"'))[0].category == "GitHub token"


def test_detects_slack_token():
    marker = "xox" + "b-" + "1234567890-" + "abcdefghijklmnop"
    assert SecretScanner().scan(diff_for('TOKEN = "' + marker + '"'))[0].category == "Slack token"


def test_detects_google_key():
    marker = "AI" + "za" + ("1" * 34)
    assert SecretScanner().scan(diff_for('TOKEN = "' + marker + '"'))[0].category == "Google API key"


def test_detects_password_assignment_without_storing_value():
    line = 'PASSWORD = "correct-horse-battery-staple"'
    findings = SecretScanner().scan(diff_for(line))
    assert findings[0].category == "Credential assignment"
    assert "correct-horse-battery-staple" not in repr(findings)


def test_detects_private_key_header():
    assert SecretScanner().scan(diff_for("-----BEGIN PRIVATE KEY-----"))[0].category == "Private key"


@pytest.mark.parametrize("line", [
    'PASSWORD = "changeme"', 'API_KEY = "your_api_key"',
    'password = "short"', 'message = "ordinary application text"',
])
def test_ignores_placeholders_and_normal_text(line):
    assert SecretScanner().scan(diff_for(line)) == ()


def test_detects_secret_in_added_line_that_looks_like_file_header():
    # The diff line becomes "+++ PASSWORD = ..." and must not be parsed as a
    # file header once the scanner is inside a hunk.
    findings = SecretScanner().scan(
        diff_for('++ PASSWORD = "secret-value-123"')
    )
    assert findings[0].category == "Credential assignment"


def test_removed_secret_is_not_reported():
    diff = (
        "diff --git a/a b/a\n--- a/a\n+++ b/a\n"
        "@@ -1 +1,0 @@\n-PASSWORD = \"removed-secret-value\"\n"
    )
    assert SecretScanner().scan(diff) == ()


def test_malformed_hunk_fails_closed():
    diff = "diff --git a/a b/a\n--- a/a\n+++ b/a\n@@ malformed @@\n"
    with pytest.raises(SecretScanError):
        SecretScanner().scan(diff)


@pytest.mark.parametrize("binary_marker", [
    "Binary files a/archive.bin and b/archive.bin differ",
    "GIT binary patch",
])
def test_binary_diff_fails_closed(binary_marker):
    diff = (
        "diff --git a/archive.bin b/archive.bin\n"
        "--- a/archive.bin\n+++ b/archive.bin\n"
        + binary_marker + "\n"
    )
    with pytest.raises(SecretScanError, match="Binary staged changes"):
        SecretScanner().scan(diff)
