# Changelog

Every release, newest first, in the [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
format. Before 1.0 a minor version may break the interface; each break is marked **Breaking**.

## [Unreleased]

### Changed

- The example topics' descriptions and guidance are read from `prompts/assets/topics/`, so every
  word the model reads is a prompt file; the words themselves are unchanged.

## [0.37.0] - 2026-12-05

### Added

- `EntryRecomputer.recompute(..., said=...)` takes what the user says is wrong with an entry,
  such as "it was one teaspoon of honey, about 20 kcal": the values it corrects change, the
  others stay, and the fields that follow are worked out again.

## [0.36.2] - 2026-12-05

### Fixed

- An entry whose `when` names today and no hour states no time: `TimeHint.stated()` returns
  `None`, so the pillar's own rule places it.

## [0.36.1] - 2026-12-05

### Fixed

- A kind of thing said at several hours is split into mentions that each carry their own share
  of the amount: "three glasses at 10, 11 and noon" is three glasses, not three times three.
- `VertexModel` caps an answer at `MAX_OUTPUT_TOKENS`; an answer that runs on is refused as
  unparsed instead of billed in full.

## [0.36.0] - 2026-12-05

### Changed

- **Breaking:** a stated time belongs to each extracted entry, not to a pillar: three glasses
  said at 10, 10:30 and 11 are three times. `ExtractedEntry.stated_time` replaces
  `PillarEntries.occurred_at_hint`, `Routed.occurred_at_hints` and `Mention.occurred_at_hint`;
  `StatedTime`, `PartOfDay` and `TimeHint` move to `farkad_ai.stated_time`. `ask_for_entries`
  takes the `entry_schema` it asks for.
- Pass one treats a thing named alone as a log, and the extraction reads an hour said without
  am or pm as the one that fits what was had.
- `core_sheet` tells the model that what a person said outranks what they usually log.

### Fixed

- `import farkad_ai` works without the `google` extra: the package root no longer exports
  `VertexModel`; import it from `farkad_ai.models.vertex` with `farkad-ai[google]` installed.

## [0.35.0] - 2026-11-25

### Changed

- **Breaking:** what makes a habit and what memory may learn are the caller's rules, not the
  engine's. `farkad_ai.memory.habits` keeps `HabitBaseline` and `UsualAmount` and loses
  `Occurrence`, `baselines_from`, `HABIT_WINDOW`, `TIMES_TO_BE_A_HABIT` and `MAX_HABITS`;
  `farkad_ai.memory.facts` keeps `Disclosure`, `Fact` and `FactSource` and loses `learn`,
  `learn_all`, `Learning`, `Remembered`, `Superseded`, `Confirmed`, `Declined` and `Refusal`.
  `core_sheet` takes the habit window as `habit_window_days`.
- **Breaking:** `farkad_ai.models.vertex.PLACEHOLDER_INPUT` is private; only `VertexModel` used it.
- The package metadata names its changelog, needs `hatchling>=1.27` to build, and says it runs on
  any operating system with Python 3 only.

## [0.34.0] - 2026-11-22

### Added

- The eval report prints the p50 and p95 seconds per capture and the share of input tokens
  served from cache. `RunScore.p50`, `RunScore.cached_input_share` and
  `CaptureScore.elapsed_seconds` back it. Replayed recordings answer instantly, so the seconds are
  meaningful on a live run only.

### Changed

- The `google` extra takes `google-genai` 3 (`>=3.0.0,<4`). Its transport is `httpx2`, which
  replaces `httpx`; `VertexModel` needed no change, and the adapter tests drive `httpx2`, now a
  `dev` dependency.

## [0.33.0] - 2026-11-20

### Added

- `ProviderName` and `connect` in `farkad_ai.eval.providers` choose a provider in one `match`,
  and `tests/test_adapter_contract.py` is the contract every adapter passes.
- `pytest` runs every gold case on its own, on recordings by default; `--live <provider>` asks
  the provider and replaces the recordings.
- The eval report lists the prompt version of every step it ran.

### Changed

- **Breaking:** the gold cases moved to `farkad_ai/eval/datasets/`, loaded by `gold_cases()`, and
  `evaluate_cases` replaces `GOLD`. `farkad-ai eval --record` is `pytest --live`.
- Each example topic's worked example is a file in `farkad_ai/prompts/assets/examples/`.
- `RecordedModel` raises `ModelUnavailableError` for a recording that does not fit the schema.
- Every word the model reads is in `farkad_ai/prompts/assets/`: what the answer schemas say about
  their fields in `schemas/*.json`, and the sheet about the person in `about_this_person.txt`
  and `usual_habit.txt`. The schemas and the prompts are byte for byte what they were, so the
  recordings still answer.

### Removed

- **Breaking:** `HEADING`, `OPENING` and `CLOSING` in `farkad_ai.memory.sheet`; `core_sheet`
  writes the whole sheet.

## [0.32.0] - 2026-11-20

### Fixed

- A number word that a dialect shortens keeps its value: the extraction prompt says that in
  Darija ربعة is four and ربعين forty. «مشيت ربعين دقيقة» was read as 30 or 50 minutes in
  every run on `gemini-3.5-flash-lite`, and as 40 after the change. The gold set holds that
  sentence.

## [0.31.0] - 2026-11-18

### Added

- The route call writes a `headline`, the capture as a short title, once in each language the
  caller names, and `Routed`, `NothingToLog` and `Logged` carry it as a mapping from language
  tag to text. Each language is a required field of the answer schema, placed last so the rest
  of the answer is written first. **Breaking:** `TwoPassCaptureEngine`, `Router` and `evaluate`
  take `headline_languages`, a mapping from each language tag to the language's name.
- A scored capture carries its `headline`, and `farkad-ai eval` reports each language's
  headline length and whether it is written in that language's script.

### Changed

- **Breaking:** `Recording` and `fingerprint` live in `farkad_ai.models.recording`, the format
  of a recorded answer, apart from the models that replay and record it.

### Removed

- **Breaking:** `list_prompts()`, which only this library's tests read.

## [0.30.0] - 2026-11-15

### Added

- A scored capture carries `elapsed_ms`, the time the engine took to answer it, including the
  calls of an answer that did not parse, so an eval run reports speed beside accuracy and cost.
  **Breaking:** `score_capture` takes `elapsed_ms`.

## [0.29.1] - 2026-11-10

### Fixed

- The memory inference answer schema is named `InferredFacts`, `InferredFact` and `InferredEnd`
  again. 0.29.0 sent the model the same schema under underscore-prefixed names, which re-keyed
  every recording of that call.

## [0.29.0] - 2026-11-10

### Removed

- **Breaking:** the `photo` prompt, which no code in this library read. A caller that briefs a
  photographed log keeps those words itself and hands them to `briefing`.

## [0.28.0] - 2026-11-09

### Changed

- **Breaking:** a typed log is routed without a transcript: pass one's answer no longer carries
  one, the `Router` hands back the words it was given, and only a log with a clip or a photo is
  answered as `TranscribedPassOne`. `routing_instructions` takes `transcribing`.
- **Breaking:** `Usage` and `Recording` carry `cached_input_tokens`, the prompt tokens Gemini
  served from its implicit cache; `Usage.answering` takes it.
- The extraction and recompute prompts put what changes per request last (the briefing, then the
  log), so the fixed words in front of them can be cached. Re-record the fixtures.
- `evaluate` takes a `briefing`.

### Removed

- **Breaking:** `TimeHint.phrase` and `StatedTime.phrase`, which nothing read.
- **Breaking:** `Superseded.replaced` and `ExtractedEntry.stale_fields`.

## [0.27.0] - 2026-11-06

### Changed

- **Breaking:** `PillarExtractor.extract` now starts on the fast tier and escalates;
  `extract_escalating` and its `tier` argument are gone.

### Removed

- **Breaking:** `farkad_ai.models.factory`: `MissingCredentialsError` moved to
  `farkad_ai.models.port`, and the rest to the CLI, its only caller.
- **Breaking:** `farkad_ai.pipeline.photo`: use `prompt("photo").format(language=...)`.
- **Breaking:** `pillar_version` and `entries_answered`, now inside `ask_for_entries`.
- **Breaking:** the `farkad-ai prompts` command.

### Fixed

- The `google` extra stays on `google-genai` 2: version 3 moves its transport to `httpx2`, and
  `VertexModel` has not been checked against that client yet.

## [0.26.0] - 2026-11-05

### Fixed

- **Breaking:** `Usage.step` is a string again. A `Usage` is stored, and the engine cannot know
  the consumer's `StrEnum` it was labelled with, so 0.25.0's stored usages did not parse back.

## [0.25.0] - 2026-11-05

### Added

- `VertexModel.choosing(choices)`: the same retrying client, asked with other tier choices, so a
  consumer builds one client with `connected(retries=)` and never a second retrying client.
- The example report shows how often the validators agreed with the gold set, each disagreement as
  a miss, and how many answers each model sent that did not parse.

### Changed

- **Breaking:** a recording is read and written as a typed `Recording`; a file with a missing or
  unknown field no longer replays.
- **Breaking:** `NoRecordedResponseError.because` is an `Unreachable`, never `None` or a string;
  its members replace `PROMPT_CHANGED` and `SCHEMA_CHANGED`.
- **Breaking:** `Usage.step` is the `StrEnum` the prompt was labelled with, not a string.
- **Breaking:** `EntryRecomputer` raises `ModelUnavailableError(output_did_not_parse)` when the
  model recomputes no entry, instead of returning no values beside a paid `Usage`.

### Removed

- **Breaking:** `VertexModel.connected(choices=)`: call `choosing` on the connected model.

## [0.24.0] - 2026-11-05

### Removed

- **Breaking:** the OpenAI and Anthropic adapters, and the `openai` and `anthropic` extras. Neither
  heard audio nor reasoned on a budget, so the README's voice and cascade rows held for Gemini
  alone; Gemini on Vertex AI is the one provider.
- **Breaking:** `ProviderModel` and `farkad_ai.models.provider`: `VertexModel` implements `Model`
  itself. `MissingCredentialsError` lives in `farkad_ai.models.factory`, and `PLACEHOLDER_INPUT`
  in `farkad_ai.models.vertex`.
- **Breaking:** `Unavailability.unsupported_request`, which only those adapters raised.

## [0.23.0] - 2026-11-05

### Added

- `CaptureScore.word_errors` and `RunScore.word_error_rate` score the transcript the engine heard
  against the case's utterance, ignoring case, punctuation and combining marks such as Arabic
  vowels, so a spoken gold set measures hearing beside routing and fields.
- `GoldCase.request(tracked)` builds the case's `CaptureRequest`; a consumer's case overrides it
  to ask with a clip instead of text.

### Changed

- **Breaking:** `score_capture` takes `heard`, the transcript the engine returned, and
  `CaptureScore` carries it.
- **Breaking:** `ProviderModel` takes its client type as a parameter, `ProviderModel[Client,
  Response]`, holds the client, and declares each tier's default model as `default_choices`. A
  provider no longer writes a constructor; the module-level `DEFAULT_CHOICES` are gone.
- **Breaking:** `ProviderModel[Client, Response, Refusal]` turns the provider's `refused_by`
  error into `provider_refused` and missing token counts into `usage_not_reported` itself: a
  provider implements `_tokens` instead of `_usage`, and `vertex.usage_of` is gone.

## [0.22.0] - 2026-10-25

### Added

- `farkad-ai prompts` lists every prompt the engine ships, with its version.

### Removed

- **Breaking:** `TwoPassCaptureEngine` no longer takes `routing_prompt` or `extraction_prompt`;
  `Router`, `PillarExtractor`, `EntryRecomputer` and `MemoryInferrer` no longer take
  `instructions`; `routing_instructions`, `prompt()` and `list_prompts()` no longer take an asset
  or a folder. Each stage asks with the prompt it ships.

### Changed

- A prompt's `instructions_version` follows what the model is asked before the per-call words:
  routing hashes its rendered catalogue and rules, extraction and recompute the template with
  the pillar's title, guidance and examples. Re-record the eval after upgrading.
- The answer schema carries only model-facing words: `PassOne`'s and `TimeHint`'s docstrings
  lost their developer notes.

### Fixed

- Pass one no longer logs a thing named only to say when another happened: "stretching after
  training" and "estiramientos después de correr" log the stretching alone.
- `farkad-ai route` requires `--text`, and stops with its usage before any model is created
  instead of routing an empty sentence.

## [0.21.0] - 2026-10-18

### Changed

- Each provider builds its own client: `VertexModel.connected(retries=...)`, and
  `ProviderModel` is typed by its response.
- **Breaking:** `memory.habits.Logged` is `Occurrence`, and `MissingCredentialsError` lives in
  `farkad_ai.models.provider`.

## [0.20.0] - 2026-10-18

### Added

- Entry recompute (`EntryRecomputer`) and habit counting (`baselines_from`).

### Changed

- **Breaking:** `core_sheet` no longer takes `habit_window`.

## [0.19.0] - 2026-10-16

### Changed

- Things named side by side stay separate mentions; only what the user said went into something
  is part of it.

## [0.18.0] - 2026-10-16

### Added

- A consumer's rules for where its pillars meet: `routing_rules=` on `TwoPassCaptureEngine` and
  `evaluate`, `rules=` on `Router`, rendered once after the pillar list.

## [0.17.0] - 2026-10-16

### Changed

- **Breaking:** the package root re-exports nothing; escalation is
  `PillarExtractor.extract_escalating`; `NothingToLog` is the one empty outcome.
- Pass one reports `states_a_lasting_fact`; `MemoryInferrer.infer(said, known, *, switched_off)`
  returns statements with an end and `asked_to_remember`; the memory sheet renders every fact in
  a marked data block.

## [0.16.0] - 2026-10-16

### Changed

- Prompts state principles, never the gold set's sentences, and the routing prompt names no
  pillar: their meaning comes from the consumer's catalogue.
- **Breaking:** `StatedTime.time_of_day` is the hour the user said or a `PartOfDay`, never a
  guessed clock. A category the user named is kept: `label_fields` are discriminators only.

### Added

- `photo_briefing(language)`.

## [0.15.0] - 2026-10-16

### Changed

- **Breaking:** the eval reports tokens, not cents, so any provider can be measured; one
  `evaluate(model, catalogue, tracked, cases)` runner, whose `GoldCase` a consumer can extend.
- A pillar declares its `label_fields`; the memory vocabulary, the content and fact limits and
  the habit window are passed in by the consumer; a recorder's `commit()` replaces its
  recordings.

## [0.14.0] - 2026-10-15

### Changed

- **Breaking:** an interface is named for its role and an implementation for how it plays it:
  `ModelPort` is `Model`, `CaptureEnginePort` is `CaptureEngine` (implemented by
  `TwoPassCaptureEngine`), `PillarSpecProtocol` is `PillarSpec`; `farkad_ai.types` moves into
  `farkad_ai.models.port`.
- Glass and cup words are named in four languages, so كأسين is 500 ml.

## [0.13.0] - 2026-10-15

### Changed

- **Breaking:** each stage has one boundary module, `port.py`; behaviour is unchanged.

## [0.12.0] - 2026-10-14

### Changed

- A stated time belongs to the mention it was said about, so "coffee at 8" no longer dates last
  night's sleep.

## [0.11.0] - 2026-10-12

### Added

- `farkad-ai eval` measures routing, field accuracy and cost per capture in five language
  groups.

### Fixed

- Transcripts are copied character for character in every language.
- The Anthropic and OpenAI adapters type-check against their SDKs.

## [0.10.0] - 2026-10-11

### Changed

- **Breaking:** one refusal type, `PillarRefused`; `FallbackModel` is gone; `create_model` takes a
  provider and a fixtures directory.

## [0.9.1] - 2026-10-10

### Fixed

- A subject the model answers matches a known one regardless of case, so a fact the user typed is
  never overwritten by a duplicate.
- The memory sheet keeps every line that fits instead of stopping at the first that does not.

## [0.9.0] - 2026-10-10

### Changed

- **Breaking:** one `CaptureEngine` over the pillars a consumer tracks replaces
  `TwoPassPipeline`, and `TrackedPillar` is what a consumer supplies for extraction.
- A recording's fingerprint carries the answer schema, so earlier recordings must be re-made.

## [0.8.0] - 2026-10-10

### Changed

- **Breaking:** the core imports no provider SDK; `ModelChoice(model, reasoning)` replaces
  `TierChoice(model, thinking_budget)`, and an adapter refuses a reasoning level it cannot honour.

### Removed

- The demo, recompute and photo prompts.

## [0.7.0] - 2026-10-02

### Removed

- Unused public names and the unused pipeline observer.

### Fixed

- Log fields that had been dropped are logged again.

## [0.6.0] - 2026-10-01

### Added

- `Usage.input_modality`: text, audio or image.

### Changed

- **Breaking:** each `ExtractedEntry` carries its own findings, so one implausible entry no longer
  marks its siblings stale.

## [0.5.1] - 2026-10-01

### Fixed

- The demo prompt describes an answer keyed by pillar and field id.

## [0.5.0] - 2026-10-01

### Changed

- **Breaking:** pass one returns `mentions`, each thing said and the one pillar that records it;
  each specialist is handed only its own.

## [0.4.0] - 2026-09-30

### Removed

- **Breaking:** commercial pricing, `cost_cents` and `pricing.py`.

## [0.3.0] - 2026-09-29

### Changed

- **Breaking:** tier choices are asked on every call, so the model behind a tier changes without
  a restart; `RecordedModel` refuses an answer recorded from another model than the one pinned.

## [0.2.0] - 2026-09-29

### Added

- Two passes: one call routes a sentence, recording or photo; one call per topic extracts it.
- Gemini on Vertex AI, Claude and OpenAI behind one interface; long-term memory; an offline eval
  on recorded answers; the `farkad-ai` command.

[Unreleased]: https://github.com/brmel/farkad-ai/compare/v0.37.0...HEAD
[0.37.0]: https://github.com/brmel/farkad-ai/compare/v0.36.2...v0.37.0
[0.36.2]: https://github.com/brmel/farkad-ai/compare/v0.36.1...v0.36.2
[0.36.1]: https://github.com/brmel/farkad-ai/compare/v0.36.0...v0.36.1
[0.36.0]: https://github.com/brmel/farkad-ai/compare/v0.35.0...v0.36.0
[0.35.0]: https://github.com/brmel/farkad-ai/compare/v0.34.0...v0.35.0
[0.34.0]: https://github.com/brmel/farkad-ai/compare/v0.33.0...v0.34.0
[0.33.0]: https://github.com/brmel/farkad-ai/compare/v0.32.0...v0.33.0
[0.32.0]: https://github.com/brmel/farkad-ai/compare/v0.31.0...v0.32.0
[0.31.0]: https://github.com/brmel/farkad-ai/compare/v0.30.0...v0.31.0
[0.30.0]: https://github.com/brmel/farkad-ai/compare/v0.29.1...v0.30.0
[0.29.1]: https://github.com/brmel/farkad-ai/compare/v0.29.0...v0.29.1
[0.29.0]: https://github.com/brmel/farkad-ai/compare/v0.28.0...v0.29.0
[0.28.0]: https://github.com/brmel/farkad-ai/compare/v0.27.0...v0.28.0
[0.27.0]: https://github.com/brmel/farkad-ai/compare/v0.26.0...v0.27.0
[0.26.0]: https://github.com/brmel/farkad-ai/compare/v0.25.0...v0.26.0
[0.25.0]: https://github.com/brmel/farkad-ai/compare/v0.24.0...v0.25.0
[0.24.0]: https://github.com/brmel/farkad-ai/compare/v0.23.0...v0.24.0
[0.23.0]: https://github.com/brmel/farkad-ai/compare/v0.22.0...v0.23.0
[0.22.0]: https://github.com/brmel/farkad-ai/compare/v0.21.0...v0.22.0
[0.21.0]: https://github.com/brmel/farkad-ai/compare/v0.20.0...v0.21.0
[0.20.0]: https://github.com/brmel/farkad-ai/compare/v0.19.0...v0.20.0
[0.19.0]: https://github.com/brmel/farkad-ai/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/brmel/farkad-ai/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/brmel/farkad-ai/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/brmel/farkad-ai/compare/v0.15.0...v0.16.0
[0.15.0]: https://github.com/brmel/farkad-ai/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/brmel/farkad-ai/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/brmel/farkad-ai/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/brmel/farkad-ai/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/brmel/farkad-ai/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/brmel/farkad-ai/compare/v0.9.1...v0.10.0
[0.9.1]: https://github.com/brmel/farkad-ai/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/brmel/farkad-ai/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/brmel/farkad-ai/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/brmel/farkad-ai/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/brmel/farkad-ai/compare/v0.5.1...v0.6.0
[0.5.1]: https://github.com/brmel/farkad-ai/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/brmel/farkad-ai/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/brmel/farkad-ai/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/brmel/farkad-ai/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/brmel/farkad-ai/releases/tag/v0.2.0
