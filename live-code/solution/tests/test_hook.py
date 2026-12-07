"""hook ضدلو رفتن کلید را روی یک مخزن Git واقعی (موقت) امتحان می‌کند."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parent.parent / "hooks"

pytestmark = pytest.mark.skipif(
    shutil.which("git") is None or sys.platform == "win32", reason="به git و یک سیستم یونیکسی نیاز دارد")

# کلید جعلی را موقع اجرا می‌سازیم تا خود این فایل شبیه کلید نباشد و hook جلوی commit شدنش را نگیرد
FAKE_KEY = "AI" + "za" + "SyD" + "x" * 32


@pytest.fixture
def repo(tmp_path):
    def run(*args, check=True):
        return subprocess.run(["git", *args], cwd=tmp_path, capture_output=True, text=True, check=check)
    run("init", "-q")
    run("config", "user.email", "t@example.com")
    run("config", "user.name", "t")
    run("config", "core.hooksPath", str(HOOKS))
    run.path = tmp_path
    return run


def commit(repo, name, text):
    (repo.path / name).write_text(text, encoding="utf-8")
    repo("add", "-f", name)
    return repo("commit", "-q", "-m", "x", check=False)


def test_normal_files_commit(repo):
    result = commit(repo, "app.py", "print('سلام')\nkey = os.environ.get('GEMINI_API_KEY')\n")
    assert result.returncode == 0, result.stderr


def test_env_file_is_blocked_and_its_content_is_never_printed(repo):
    result = commit(repo, ".env", f"GEMINI_API_KEY={FAKE_KEY}\n")
    assert result.returncode != 0
    assert ".env" in result.stderr
    assert FAKE_KEY not in result.stderr + result.stdout


def test_key_inside_code_is_blocked_with_file_and_line(repo):
    result = commit(repo, "ask.py", f"import os\n\nclient = Client(api_key='{FAKE_KEY}')\n")
    assert result.returncode != 0
    assert "ask.py:3" in result.stderr                       # شماره خط درست
    assert FAKE_KEY not in result.stderr + result.stdout


def test_assignment_of_a_long_value_is_blocked(repo):
    result = commit(repo, "settings.txt", "GEMINI_API_KEY=" + "a1b2c3d4e5" * 4 + "\n")
    assert result.returncode != 0


@pytest.mark.parametrize("code", [
    "usage = {'input_tokens': result.input_tokens, 'output_tokens': result.output_tokens}\n",
    "trace.add(agent, note, input_tokens=result.input_tokens, output_tokens=result.output_tokens)\n",
    "max_tokens=8000\nsecret_santa_list = build_secret_santa_list_for_everyone\n",
    "token = os.environ.get('GEMINI_API_KEY')\napi_key = settings.gemini.api_key_value_for_client\n",
    "GEMINI_API_KEY=کلید-خودتان-را-اینجا-بگذارید\n",
])
def test_ordinary_code_that_mentions_tokens_and_keys_is_not_blocked(repo, code):
    # ایراد واقعی: الگوی گشاد، «input_tokens=result.input_tokens» را کلید می‌دانست و commit درست را می‌بست
    assert commit(repo, "ok.py", code).returncode == 0


@pytest.mark.parametrize("code", [
    'client = Client(api_key="' + "q" * 12 + "-" + "w" * 12 + '")\n',
    "API_SECRET = '" + "z9" * 12 + "'\n",
    "export GEMINI_API_KEY=" + "ab12" * 8 + "\n",
])
def test_real_looking_assignments_are_still_blocked(repo, code):
    assert commit(repo, "leak.py", code).returncode != 0


def test_the_example_env_with_a_placeholder_is_allowed(repo):
    result = commit(repo, ".env.example", "GEMINI_API_KEY=کلید-خودتان-را-اینجا-بگذارید\nQUIZ_AI_MODEL=gemini-3.5-flash-lite\n")
    assert result.returncode == 0, result.stderr


def test_removing_a_leaked_key_is_allowed(repo):
    repo("config", "core.hooksPath", "/dev/null")             # نشت قبلی را بدون hook بساز
    assert commit(repo, "old.py", f"k = '{FAKE_KEY}'\n").returncode == 0
    repo("config", "core.hooksPath", str(HOOKS))
    result = commit(repo, "old.py", "k = os.environ['GEMINI_API_KEY']\n")   # فقط حذف و اصلاح
    assert result.returncode == 0, result.stderr


def test_the_exact_key_from_the_local_env_is_blocked_whatever_its_format(repo):
    odd_key = "Zq-" + "odd.format_" + "7" * 20                    # قالبی که هیچ الگویی نمی‌شناسد
    (repo.path / ".env").write_text(f"GEMINI_API_KEY={odd_key}\n", encoding="utf-8")   # فقط روی دیسک، staged نیست
    result = commit(repo, "client.py", f'Client("{odd_key}")\n')
    assert result.returncode != 0
    assert "client.py:1" in result.stderr and ".env" in result.stderr
    assert odd_key not in result.stderr + result.stdout


def test_a_short_or_missing_env_value_does_not_cause_false_alarms(repo):
    (repo.path / ".env").write_text("GEMINI_API_KEY=x\n", encoding="utf-8")
    assert commit(repo, "app.py", "x = 'x'\n").returncode == 0


def test_no_verify_is_the_explicit_escape_hatch(repo):
    (repo.path / ".env").write_text(f"GEMINI_API_KEY={FAKE_KEY}\n", encoding="utf-8")
    repo("add", "-f", ".env")
    assert repo("commit", "-q", "-m", "x", "--no-verify", check=False).returncode == 0
