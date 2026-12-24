# farkad-ai

[![CI](https://github.com/brmel/farkad-ai/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/brmel/farkad-ai/actions/workflows/ci.yml)
![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-blue)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

The AI engine behind [Farkad](https://farkad.web.app): a sentence about what you ate, drank or
did, in English, French, Arabic, Spanish or a mix of them, becomes structured health entries.
Pre-1.0: a minor version may break the API, as the [release notes](https://github.com/brmel/farkad-ai/releases) mark.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/demo/dark.gif">
    <img src="docs/demo/light.gif" width="420" alt="Typing “Two eggs, un grand verre d'eau, slept badly” into the Farkad demo, which answers with a water, a food and a sleep entry">
  </picture>
  <br>
  <sub>Recorded from the <a href="https://farkad.web.app/try">live demo</a>, which runs this engine.</sub>
</p>

## Try it

```bash
pip install "farkad-ai @ git+https://github.com/brmel/farkad-ai"
farkad-ai capture --text "I drank 500 ml of water"
```

```json
{
  "transcript": "I drank 500 ml of water",
  "language": "en",
  "headline": {"en": "500 ml water", "fr": "500 ml d'eau", "ar": "500 مل ماء", "es": "500 ml de agua"},
  "entries": {"water": [{"category": "water", "count": null, "volume_ml": 500.0}]},
  "refused": {}
}
```

No API key is needed for the gold set's sentences, which replay recorded Gemini answers. Any
other sentence needs a live model: install `farkad-ai[google]` and add `--provider vertex`.

## Check a change

Three commands, from cheapest to most real:

| Command | What it runs | Cost |
| --- | --- | --- |
| `pytest` | every unit and contract test, on scripted and recorded answers | free, offline |
| `farkad-ai eval` | the 16-sentence gold set through the whole pipeline; exits 1 and prints each `Miss:` | free, offline |
| `farkad-ai eval --language fr --provider vertex` | one language's cases on the live model | a few calls |

A change to a prompt, a schema or a topic needs new recordings, as
[CONTRIBUTING](CONTRIBUTING.md#recordings) says.

## Status

Gold set on `gemini-3.5-flash-lite`, recorded 2026-12-05 (`farkad-ai eval` for the full table):

| Language | Cases | Routing | Fields | Validators |
| --- | --: | --: | --: | --: |
| English | 3 | 100% | 100% | 100% |
| French | 3 | 100% | 100% | 100% |
| Arabic, with Darija | 4 | 100% | 100% | 100% |
| Spanish | 3 | 100% | 100% | 100% |
| Code-switched | 3 | 100% | 100% | 100% |

Too small to be a benchmark: it catches a regression in a prompt or a schema.

**Done**

- ✅ Text, [voice](https://ai.google.dev/gemini-api/docs/audio) and [photo](https://ai.google.dev/gemini-api/docs/image-understanding) input
- ✅ Two passes: route to topics, then extract each topic in parallel
- ✅ [Structured output](https://ai.google.dev/gemini-api/docs/structured-output) validated with [Pydantic](https://docs.pydantic.dev)
- ✅ A [cascade](https://arxiv.org/abs/2305.05176) to a stronger model when an answer does not parse
- ✅ A [reasoning budget](https://ai.google.dev/gemini-api/docs/thinking) per tier and [implicit caching](https://ai.google.dev/gemini-api/docs/caching)
- ✅ Four languages and code-switching in one sentence, with a headline in each language
- ✅ Long-term memory of facts and habits, briefed to both passes
- ✅ Recompute of derived fields after an edit
- ✅ Recorded answers, so tests and the eval run offline and give the same result every time

**Next**

- A second provider adapter, proving the `Model` port beyond Gemini
- A larger gold set, with sentences from real use
- A live run of the eval on a schedule, beside the offline one CI runs
- A release on PyPI

Left out on purpose: [RAG](https://arxiv.org/abs/2005.11401), because a person's memory fits in
the prompt; fine-tuning, because prompts and the gold set iterate faster; and
[agents](https://www.anthropic.com/research/building-effective-agents), because a fixed pipeline
is cheaper and reproducible.

## Public API

Everything a consumer imports comes from `farkad_ai`, except the Gemini adapter
(`farkad_ai.models.vertex`, which needs the `google` extra) and the eval (`farkad_ai.eval`). Any
other module may change without notice, the example topics below included.

```python
import asyncio

from farkad_ai import CaptureRequest, Logged, RecordedModel, TwoPassCaptureEngine
from farkad_ai.eval.example import (
    EXAMPLE_CATALOGUE,
    EXAMPLE_PILLARS,
    HEADLINE_LANGUAGES,
    RECORDINGS,
)

engine = TwoPassCaptureEngine(
    RecordedModel(RECORDINGS), EXAMPLE_CATALOGUE, headline_languages=HEADLINE_LANGUAGES
)
request = CaptureRequest(tracked=EXAMPLE_PILLARS, text="I drank 500 ml of water")
match asyncio.run(engine.capture(request)):
    case Logged(extracted=(water,)):
        print(water.pillar, water.entries[0].values["volume_ml"])
```

| For | Names |
| --- | --- |
| Capturing | `TwoPassCaptureEngine`, `CaptureEngine`, `CaptureRequest`, `CaptureOutcome` |
| What was captured | `Logged`, `NothingToLog`, `NothingToLogReason`, `Heard`, `PillarEntries`, `PillarRefused`, `ExtractedEntry`, `Finding`, `StatedTime`, `PartOfDay` |
| Describing a pillar | `TrackedPillar` |
| Correcting an entry | `EntryRecomputer`, `Recomputation` |
| Memory | `Disclosure`, `Fact`, `FactSource`, `EmptyFactError`, `HabitBaseline`, `UsualAmount`, `core_sheet`, `briefed`, `folded` |
| Asking a model | `Model`, `Prompt`, `PipelineStep`, `Completion`, `MediaBlob`, `MediaType`, `InputModality` |
| Choosing a model | `ModelTier`, `ModelChoice`, `Reasoning`, `TierChoices`, `fixed` |
| What a call cost, or why it failed | `Usage`, `ModelUnavailableError`, `Unavailability`, `MissingCredentialsError` |
| Replaying and recording | `RecordedModel`, `RecordingModel`, `NoRecordedResponseError` |
| Scoring, from `farkad_ai.eval` | `GoldCase`, `evaluate`, `Scored`, `CaptureScore`, `RunScore` |

## How it works

A capture is a fixed pipeline of model calls: the code decides every step. A *pillar* is a topic
the user tracks, such as food, water or sleep.

```mermaid
flowchart TD
    input["Text · voice · photo"] --> route["① Route<br/>topics, a headline in each language,<br/>and a transcript for voice or photo"]
    memory[("Memory<br/>facts · habits")] -. briefing .-> route
    route --> extract["② Extract<br/>one call per topic, in parallel"]
    memory -. briefing .-> extract
    extract --> parsed{"Parses?"}
    parsed -- no --> stronger["Ask the stronger model"] --> parsed
    parsed -- yes --> entries["Structured entries"]
    edit["An edited entry"] --> recompute["Recompute"] --> entries
    route -. lasting fact .-> memory
    entries -. habits .-> memory
```

The result is `Logged` or `NothingToLog`, each with what was heard and the token usage of every
call, one whose answer did not parse included; `ModelUnavailableError.usages` holds the same when the
whole capture fails. A topic that still fails on the stronger model is reported in `Logged.refused`, and the
others are kept. A response that reports no token counts
adds nothing to either, since its size is unknown.

| Folder | Holds |
| --- | --- |
| `pipeline/` | the `CaptureEngine` port, `TwoPassCaptureEngine`, the results |
| `routing/` | pass one: topics, language, transcript, headline |
| `extraction/` | pass two per topic, its escalation, and recompute after an edit |
| `memory/` | lasting facts, habit baselines, and the briefing both passes receive |
| `models/` | the `Model` port; `vertex.py` (Gemini), `recorded.py` (replay and record) |
| `prompts/` | every word the model reads, versioned by hash |
| `eval/` | the gold set, scoring, recordings and the example topics |

A new vendor is one file implementing `Model` and one case in `eval/providers.py`;
`tests/models/test_adapter_contract.py` holds what every adapter must pass.

[Contributing](CONTRIBUTING.md) · [Releases](https://github.com/brmel/farkad-ai/releases) · [Security](SECURITY.md) · [Apache 2.0](LICENSE)
