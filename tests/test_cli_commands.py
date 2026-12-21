import gc
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pytest

from farkad_ai.cli import main
from farkad_ai.eval.example import Language, gold_cases


def run(*command: str) -> tuple[int, str]:
    stdout = StringIO()
    with patch("sys.stdout", stdout):
        code = main(list(command))
    return code, stdout.getvalue()


def without_seconds(table: str) -> list[list[str]]:
    rows = [line.split("|") for line in table.splitlines()]
    seconds = next(column for column, name in enumerate(rows[0]) if "Seconds" in name)
    return [row[:seconds] + row[seconds + 1 :] for row in rows]


def test_the_example_eval_replays_each_language_the_same_way_every_time() -> None:
    (code, table), (_, again) = run("eval"), run("eval")

    assert code == 0
    assert without_seconds(table) == without_seconds(again)
    cases = {language: 3 for language in Language} | {Language.ar: 4}
    for language, count in cases.items():
        assert f"| {language} | {count} |" in table


def test_eval_on_one_language_scores_only_its_cases() -> None:
    code, table = run("eval", "--language", "fr")

    assert code == 0
    assert "| fr | 3 |" in table
    assert "| en | 3 |" not in table


def test_eval_exits_1_and_names_the_field_when_a_case_misses() -> None:
    water = next(case for case in gold_cases() if case.routes == ("water",))
    wrong = water.model_copy(update={"expected": {"water": ({"volume_ml": 499.0},)}})

    with patch("farkad_ai.cli.gold_cases", return_value=[wrong]):
        code, table = run("eval")

    assert code == 1
    assert "water.volume_ml wanted 499.0, got 500.0" in table


@pytest.mark.parametrize(
    ("text", "code", "said"),
    [
        ("I drank 500 ml of water", 0, '"volume_ml": 500.0'),
        ("a sentence nobody recorded", 1, "--provider"),
    ],
)
def test_capture_replays_the_gold_set_and_names_the_flag_for_any_other_sentence(
    text: str, code: int, said: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["capture", "--text", text]) == code
    assert said in "".join(capsys.readouterr())


CREDENTIAL_VARIABLES = (
    "GOOGLE_APPLICATION_CREDENTIALS",
    "GOOGLE_CLOUD_PROJECT",
    "GOOGLE_API_KEY",
    "GEMINI_API_KEY",
)


def test_vertex_without_credentials_names_what_to_set_in_one_line(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    pytest.importorskip("google.genai")
    for variable in CREDENTIAL_VARIABLES:
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("CLOUDSDK_CONFIG", str(tmp_path))
    monkeypatch.setenv("NO_GCE_CHECK", "True")

    assert main(["eval", "--provider", "vertex"]) == 1
    # google-genai's client finaliser schedules aclose() on whichever event loop is running when
    # it is collected, and fails there when construction failed (google/genai/_api_client.py).
    gc.collect()
    error = capsys.readouterr().err
    assert "GOOGLE_CLOUD_PROJECT" in error
    assert error.count("\n") == 1
