import json
import re
from pathlib import Path

import pytest

import farkad_ai
import farkad_ai.eval
from farkad_ai.cli import main

README = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")


def section(title: str) -> str:
    return README.split(f"## {title}\n", 1)[1].split("\n## ", 1)[0]


def block(language: str, within: str) -> str:
    return section(within).split(f"```{language}\n", 1)[1].split("```", 1)[0]


def test_the_public_names_are_the_documented_ones() -> None:
    documented = {
        name
        for row in section("Public API").splitlines()
        if row.startswith("| ")
        for name in re.findall(r"`(\w+)`", row)
    }

    assert documented == {*farkad_ai.__all__, *farkad_ai.eval.__all__}


def test_the_command_shown_prints_the_answer_shown(capsys: pytest.CaptureFixture[str]) -> None:
    (sentence,) = re.findall(r'--text "(.+)"', block("bash", "Try it"))

    assert main(["capture", "--text", sentence]) == 0
    assert json.loads(capsys.readouterr().out) == json.loads(block("json", "Try it"))


def test_the_code_shown_runs(capsys: pytest.CaptureFixture[str]) -> None:
    exec(compile(block("python", "Public API"), "README.md", "exec"), {"__name__": "readme"})

    assert capsys.readouterr().out == "water 500.0\n"
