# Contributing

Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md). Report a vulnerability as
[SECURITY.md](SECURITY.md) says.

- **A sentence the engine gets wrong**: open a [wrong extraction](https://github.com/brmel/farkad-ai/issues/new?template=wrong_extraction.yml)
  issue; it becomes a gold-set case.
- **A bug**: open a [bug report](https://github.com/brmel/farkad-ai/issues/new?template=bug_report.yml).
- **A feature**: open an issue before writing code.

## Setting up

Python 3.13, the version CI runs:

```bash
git clone https://github.com/brmel/farkad-ai && cd farkad-ai
uv venv --python 3.13 && source .venv/bin/activate
uv pip install -e ".[dev]"
```

Add `google` to the extras to work on the Vertex adapter.

## The checks

```bash
ruff check . && ruff format --check . && mypy farkad_ai tests && pytest
```

They run offline on scripted and recorded answers; no API key is needed. CI runs them with
`.[dev]` alone, where the core must import no provider SDK, and with `.[dev,google]`.

## Recordings

Each recording in `farkad_ai/eval/recordings/` is keyed by a hash of the tier, the answer schema,
the instructions and the input. Changing a prompt, a schema or an example topic leaves sentences
with no recorded answer, and `pytest` fails saying which changed. Record new answers on a live
model, which spends money on your account and replaces every recording:

```bash
pytest tests/evaluation/test_gold.py --live vertex
```

If you cannot record on Vertex, say so in the pull request and the maintainer records them.

## Adding a topic, a prompt or a provider

- **A topic** is a line in `farkad_ai/eval/pillars.py` naming its entry schema, its words in
  `farkad_ai/prompts/assets/topics/`, its worked example in `farkad_ai/prompts/assets/examples/`
  and its cases in `farkad_ai/eval/datasets/example.json`.
- **A prompt** is a text file in `farkad_ai/prompts/assets/`; what an answer's schema says about
  each field is in `farkad_ai/prompts/assets/schemas/`.
- **A provider** implements the `Model` port (`farkad_ai/models/port.py`) in a new module beside
  `farkad_ai/models/vertex.py`, which is the pattern: send the prompt with its schema as a
  structured answer; refuse audio or images it cannot read, and the SDK's own refusals, with
  `provider_refused`; turn an answer that fails the schema into `output_did_not_parse` and
  missing token counts into `usage_not_reported`; honour every `Reasoning` level; build its client
  in `connected()`. Name it in `farkad_ai/eval/providers.py`,
  and give its SDK an extra and a mypy override in `pyproject.toml` and a place in CI's matrix.

A topic or a prompt needs new recordings.

## Tests and names

- A test's name states the behaviour. A test that cannot fail is deleted.
- No test calls a live model: use a scripted `Model` from `tests/support.py`, or recordings.
- Names are whole words. A comment states only a constraint the code cannot, citing its source.
- A change to how input becomes entries updates the README's diagram. The demo GIFs are recorded with
  `uv run --no-project --with playwright==1.64.0 python docs/demo/record.py`.

## Pull requests

A pull request holds one change and a test that fails without it, and says what a caller would
notice. The maintainer merges it with a merge commit once CI passes.

## Releasing

Maintainers release; a release is immutable, so a wrong wheel is fixed by a new version.

1. Bump `version` in `pyproject.toml`, merge to `main`, and wait for CI to pass.
2. Tag the merge `vX.Y.Z` and push the tag.
3. `git archive vX.Y.Z | tar -x -C <dir>`, then `uv build` in `<dir>`.
4. `gh release create vX.Y.Z <dir>/dist/*`, its notes saying what a caller notices since the
   last release, and marking a break of the interface **Breaking**.
5. Check that `curl -sL <wheel url> | shasum -a 256` matches the local wheel: projects that
   depend on a release pin its URL and digest.
