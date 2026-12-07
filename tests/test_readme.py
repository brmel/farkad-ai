import json
import re
from pathlib import Path

import pytest

from farkad_ai.cli import main

README = Path(__file__).parent.parent / "README.md"


def test_the_readmes_capture_prints_what_the_readme_shows(
    capsys: pytest.CaptureFixture[str],
) -> None:
    readme = README.read_text(encoding="utf-8")
    command = re.search(r'^farkad-ai capture --text "(.+)"$', readme, re.MULTILINE)
    shown = re.search(r"```json\n(.*?)```", readme, re.DOTALL)
    assert command is not None
    assert shown is not None

    assert main(["capture", "--text", command.group(1)]) == 0

    assert json.loads(capsys.readouterr().out) == json.loads(shown.group(1))
