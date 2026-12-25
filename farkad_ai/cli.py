from __future__ import annotations

import argparse
import asyncio
import json
import sys

from farkad_ai.eval.example import (
    HEADLINE_LANGUAGES,
    Language,
    evaluate_cases,
    gold_cases,
    misses,
    report,
)
from farkad_ai.eval.pillars import EXAMPLE_CATALOGUE, EXAMPLE_PILLARS
from farkad_ai.eval.providers import ProviderName, connect
from farkad_ai.models.port import MissingCredentialsError, Model, ModelUnavailableError
from farkad_ai.models.recorded import NoRecordedResponseError
from farkad_ai.pipeline.engine import TwoPassCaptureEngine
from farkad_ai.pipeline.port import CaptureRequest, Logged
from farkad_ai.routing.port import NothingToLog


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        model = connect(args.provider)
    except (MissingCredentialsError, ImportError) as error:
        sys.stderr.write(f"The model could not be connected: {error}\n")
        return 1
    if args.command == "capture":
        return _print_capture(model, args.text)
    return _score(model, args.language)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="farkad-ai", description="The AI engine behind Farkad")
    commands = parser.add_subparsers(dest="command", required=True)

    capture = commands.add_parser("capture", help="Turn one sentence into entries")
    capture.add_argument("--text", required=True, help="The sentence to log")
    _add_provider(capture)

    scored = commands.add_parser("eval", help="Score the gold set; exits 1 when any case misses")
    scored.add_argument(
        "--language",
        type=Language,
        choices=list(Language),
        help="Only this language's cases: a live run of a few calls",
    )
    _add_provider(scored)
    return parser


def _add_provider(command: argparse.ArgumentParser) -> None:
    command.add_argument(
        "--provider",
        type=ProviderName,
        choices=list(ProviderName),
        default=ProviderName.recorded,
    )


def _score(model: Model, language: Language | None) -> int:
    cases = [case for case in gold_cases() if language in (None, case.language)]
    run = asyncio.run(evaluate_cases(model, cases))
    sys.stdout.write(report(run))
    return 1 if misses(run) else 0


def _print_capture(model: Model, text: str) -> int:
    engine = TwoPassCaptureEngine(model, EXAMPLE_CATALOGUE, headline_languages=HEADLINE_LANGUAGES)
    try:
        outcome = asyncio.run(engine.capture(CaptureRequest(tracked=EXAMPLE_PILLARS, text=text)))
    except NoRecordedResponseError:
        sys.stderr.write(
            "Only the gold set's sentences are recorded: capture another with --provider vertex\n"
        )
        return 1
    except ModelUnavailableError as error:
        sys.stderr.write(f"The model did not answer: {error}\n")
        return 1
    heard = {
        "transcript": outcome.heard.transcript,
        "language": outcome.heard.language,
        "headline": dict(outcome.heard.headline),
    }
    match outcome:
        case Logged():
            answer = {
                **heard,
                "entries": {
                    each.pillar: [entry.values for entry in each.entries]
                    for each in outcome.extracted
                },
                "refused": {each.pillar: each.because.value for each in outcome.refused},
            }
        case NothingToLog():
            answer = {**heard, "nothing_to_log": outcome.reason.value}
    sys.stdout.write(f"{json.dumps(answer, indent=2, ensure_ascii=False, default=str)}\n")
    return 0
