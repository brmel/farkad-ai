# Contributing

Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md).

- **A sentence the engine gets wrong**: open a [wrong extraction](https://github.com/brmel/farkad-ai/issues/new?template=wrong_extraction.yml)
  issue; it becomes a gold-set case.
- **A bug**: open a [bug report](https://github.com/brmel/farkad-ai/issues/new?template=bug_report.yml).
- **A feature**: open an issue before writing code. Adapters for other providers and gold-set
  cases in more languages are welcome, and issues labelled
  [good first issue](https://github.com/brmel/farkad-ai/labels/good%20first%20issue) are sized
  for a first pull request.
- **A vulnerability**: follow [SECURITY.md](SECURITY.md).

## Setting up

Python 3.13, the version CI runs. With [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/brmel/farkad-ai && cd farkad-ai
uv venv --python 3.13 && source .venv/bin/activate
uv pip install -e ".[dev]"
```

With pip, the last two lines are `python3.13 -m venv .venv && source .venv/bin/activate` and
`pip install -e ".[dev]"`. Add `google` to the extras to work on the Vertex adapter.

## The checks

```bash
ruff check . && ruff format --check . && mypy farkad_ai tests && pytest
```

They run offline on scripted and recorded answers; no API key is needed. CI runs them twice:
with `.[dev]` alone, where the core must import no provider SDK and the adapter tests are
skipped, and with `.[dev,google]`, where the adapter is type-checked and tested against the real
SDK.

## The eval and its recordings

`pytest` runs the engine on every gold case in `farkad_ai/eval/datasets/*.json` and names a failing
case by its language and sentence; `farkad-ai eval` prints the same scores as a table, on the example topics
in `farkad_ai/eval/pillars.py`, replaying the answers in `farkad_ai/eval/recordings/`. Each
recording is keyed by a hash of the tier, the answer schema, the instructions and the input
(`farkad_ai/models/recording.py`). Changing a prompt, a schema or an example topic therefore
leaves sentences with no recorded answer, and `pytest` fails saying whether the prompt or the
schema changed. Record new answers on a live model:

```bash
pytest tests/test_gold.py --live vertex
```

Recording asks the model about every gold sentence, which spends money on your account, and
replaces every recording. The committed recordings, and the README's table, come from Vertex;
update the table from the new output. If you cannot record on Vertex, say so in the pull request
and the maintainer records them.

## Adding a topic or a prompt

A topic is a line in `farkad_ai/eval/pillars.py` naming its entry schema, the words the model
reads about it in `farkad_ai/prompts/assets/topics/`, its worked example in
`farkad_ai/prompts/assets/examples/`, and its examples added to
`farkad_ai/eval/datasets/example.json`; a prompt is a text file in `farkad_ai/prompts/assets/`, and
the words an answer's schema says about each field are in `farkad_ai/prompts/assets/schemas/`.
All need new recordings.

## Adding a model provider

Implement the `Model` port (`farkad_ai/models/port.py`) in a new module beside
`farkad_ai/models/vertex.py`, which is the pattern: send the prompt with its schema as a
structured answer, accept audio and images or refuse them with `provider_refused`, honour every
`Reasoning` level, turn the SDK's refusal into `provider_refused`, an answer that fails the schema
into `output_did_not_parse` and missing token counts into `usage_not_reported`, and build its
client in `connected()`. Name it in `farkad_ai/eval/providers.py`, and give its SDK an extra and a
mypy override in `pyproject.toml` and a place in CI's matrix; no other module imports it.

## Tests and names

- A test's name states the behaviour: `test_a_refusal_neither_tier_can_answer_is_never_paid_for_twice`.
  A test that cannot fail is deleted.
- No test calls a live model: it uses a scripted `Model` from `tests/support.py`, or recordings.
- Names are whole words. An interface is named for the role it plays and an implementation for
  how it plays it: `Model` and `RecordedModel`, `CaptureEngine` and `TwoPassCaptureEngine`. The
  types that cross a package's boundary live in its `port.py`.
- A comment states only a constraint the code cannot, citing its source, as in
  `farkad_ai/models/vertex.py`.

## The README

- A change to how input becomes entries updates the README's diagram in the same pull request.
- The demo GIFs are recorded from the live site, in light and dark, with one call to its model:
  `uv run --no-project --with playwright==1.64.0 python docs/demo/record.py`. Run
  `python -m playwright install chromium` the first time.

## Pull requests

A pull request holds one change and a test that fails without it. A change a caller would
notice adds a line under Unreleased in [CHANGELOG.md](CHANGELOG.md). The maintainer reviews it
against this file and the issue it answers, and merges it with a merge commit once CI passes.

## Releasing

Maintainers release; a release is immutable, so a wrong wheel is fixed by a new version.

1. Bump `version` in `pyproject.toml`, move `CHANGELOG.md`'s Unreleased entries under
   `## [X.Y.Z] - YYYY-MM-DD` with its compare link, merge to `main`, and wait for CI to pass.
2. Tag the merge `vX.Y.Z` and push the tag.
3. `git archive vX.Y.Z | tar -x -C <dir>`, then `uv build` in `<dir>`.
4. `gh release create vX.Y.Z <dir>/dist/*`, with that version's changelog entries as its notes.
5. Check that `curl -sL <wheel url> | shasum -a 256` matches the local wheel: projects that
   depend on a release pin its URL and digest.
