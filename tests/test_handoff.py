import subprocess
import sys

import pytest

from staffelstab.cli import main
from staffelstab.core import block, build, run_tests
from staffelstab.redact import MASK, redact


def run(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    run(tmp_path, "init", "-b", "main")
    run(tmp_path, "config", "user.email", "t@example.com")
    run(tmp_path, "config", "user.name", "T")
    run(tmp_path, "config", "commit.gpgsign", "false")
    (tmp_path / "app.py").write_text("x = 1\n")
    (tmp_path / ".env").write_text("COLOR=old\n")
    run(tmp_path, "add", "-f", ".")
    run(tmp_path, "commit", "-m", "first")
    return tmp_path


# Built from pieces so secret scanners do not flag this file.
@pytest.mark.parametrize("secret", [
    "sk-" + "a1B2" * 8,
    "ghp_" + "a1B2" * 9,
    "AKIA" + "ABCD" * 4,
    "-----BEGIN RSA PRIVATE " + "KEY-----\nabc\n-----END RSA PRIVATE " + "KEY-----",
])
def test_known_keys(secret):
    text, n = redact(f"before {secret} after")
    assert text == f"before {MASK} after" and n == 1


@pytest.mark.parametrize("line", [
    'password = "hunter22"', "+DB_PASSWORD=hunter22", '"api_key": "hunter22"',
    "postgres://me:hunter22@host/db", "  secret: hunter22",
])
def test_assignments(line):
    assert "hunter22" not in redact(line)[0]


@pytest.mark.parametrize("line", [
    "token = get_token()", "max_tokens = 4096", "for token in tokens:", "https://example.com/a",
])
def test_normal_code_is_kept(line):
    assert redact(line) == (line, 0)


def test_report(repo):
    (repo / "app.py").write_text('x = 2\npassword = "hunter22"\n')
    (repo / "new.py").write_text("")
    text, n = build(repo, goal="Ship it", next_step="Fix x", notes=["No new packages"])
    for part in ("Ship it", "Fix x", "No new packages", "new.py", "+x = 2", "first", "Not run"):
        assert part in text
    assert "hunter22" not in text and n == 1


def test_env_contents_are_hidden(repo):
    (repo / ".env").write_text("COLOR=confidential\n")
    text, _ = build(repo)
    assert ".env" in text and "confidential" not in text


def test_since(repo):
    (repo / "app.py").write_text("x = 3\n")
    run(repo, "commit", "-am", "second")
    text, _ = build(repo, since="HEAD~1")
    assert "second" in text and "+x = 3" in text


def test_since_rejects_options(repo):
    assert main(["-C", str(repo), "--since=--output=evil"]) == 1
    assert not (repo / "evil").exists()


def test_failed_tests_are_reported(repo):
    result = run_tests(repo, f'"{sys.executable}" -c "print(12345); raise SystemExit(3)"')
    text, _ = build(repo, tests=result)
    assert "FAILED (exit code 3)" in text and "12345" in text


def test_timeout(repo):
    result = run_tests(repo, f'"{sys.executable}" -c "import time; time.sleep(3)"', timeout=1)
    assert "TIMED OUT" in build(repo, tests=result)[0]


def test_empty_repo(tmp_path):
    run(tmp_path, "init")
    (tmp_path / "a.py").write_text("")
    assert "a.py" in build(tmp_path)[0]


def test_fence_grows():
    assert block("```").startswith("````")


def test_cli(repo, tmp_path, capsys):
    assert main(["-C", str(repo), "-o", str(tmp_path / "out.md")]) == 0
    assert "# AI handoff" in (tmp_path / "out.md").read_text(encoding="utf-8")
    assert main(["-C", str(repo / "missing")]) == 1
    assert "folder not found" in capsys.readouterr().err
