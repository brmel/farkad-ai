import asyncio
from collections.abc import Callable
from datetime import timedelta
from unittest.mock import AsyncMock, Mock

import pytest
from pydantic import BaseModel

pytest.importorskip("google.genai")

import google.auth
import httpx2
from google.auth.exceptions import TransportError as SignInTransportError
from google.genai import types
from google.oauth2.credentials import Credentials

from farkad_ai.models.port import (
    ModelChoice,
    ModelTier,
    ModelUnavailableError,
    PipelineStep,
    Prompt,
    Unavailability,
    Usage,
    fixed,
)
from farkad_ai.models.vertex import MAX_OUTPUT_TOKENS, Retries, VertexModel

ATTEMPTS = 3
EACH_ATTEMPT = timedelta(milliseconds=50)
CHOSEN = "gemini-chosen"
REAL_SLEEP = asyncio.sleep
ANSWER = {
    "candidates": [{"content": {"role": "model", "parts": [{"text": '{"said": "a meal"}'}]}}],
    "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5},
}


class Said(BaseModel):
    said: str


def answered(metadata: types.GenerateContentResponseUsageMetadata | None) -> Mock:
    return Mock(parsed={"said": "a meal"}, usage_metadata=metadata)


def counted(*, prompt: int | None, candidates: int | None, cached: int | None = None) -> Mock:
    return answered(
        types.GenerateContentResponseUsageMetadata(
            prompt_token_count=prompt,
            candidates_token_count=candidates,
            cached_content_token_count=cached,
        )
    )


async def vertex_usage(response: Mock) -> Usage:
    client = Mock()
    client.aio.models.generate_content = AsyncMock(return_value=response)
    asked = Prompt(step=PipelineStep.routing, instructions="Route", instructions_version="v1")
    completion = await VertexModel(client).complete(asked, schema=Said, tier=ModelTier.fast)
    return completion.usage


@pytest.mark.anyio
@pytest.mark.parametrize(
    "response",
    [
        answered(None),
        counted(prompt=None, candidates=800),
    ],
    ids=["no usage", "no input count"],
)
async def test_an_answer_that_does_not_count_its_tokens_is_refused(response: Mock) -> None:
    with pytest.raises(ModelUnavailableError) as refused:
        await vertex_usage(response)

    assert refused.value.because is Unavailability.usage_not_reported


@pytest.mark.anyio
async def test_a_counted_answer_reports_its_tokens() -> None:
    usage = await vertex_usage(counted(prompt=9_000, candidates=800))

    assert (usage.input_tokens, usage.cached_input_tokens, usage.output_tokens) == (9_000, 0, 800)


@pytest.mark.anyio
async def test_the_tokens_served_from_the_cache_are_reported() -> None:
    usage = await vertex_usage(counted(prompt=9_000, candidates=800, cached=7_000))

    assert usage.cached_input_tokens == 7_000


@pytest.mark.anyio
async def test_an_answer_with_no_words_still_reports_what_it_read() -> None:
    usage = await vertex_usage(counted(prompt=9_000, candidates=None))

    assert (usage.input_tokens, usage.output_tokens) == (9_000, 0)


@pytest.mark.anyio
async def test_an_answer_that_runs_on_is_cut_short_and_refused_as_unparsed() -> None:
    client = Mock()
    client.aio.models.generate_content = AsyncMock(
        return_value=Mock(parsed=None, usage_metadata=None)
    )
    asked = Prompt(step=PipelineStep.routing, instructions="Route", instructions_version="v1")

    with pytest.raises(ModelUnavailableError) as refused:
        await VertexModel(client).complete(asked, schema=Said, tier=ModelTier.fast)

    config = client.aio.models.generate_content.await_args.kwargs["config"]
    assert config.max_output_tokens == MAX_OUTPUT_TOKENS
    assert refused.value.because is Unavailability.output_did_not_parse


HANGS = 0
DROPS = -1


class Vertex:
    def __init__(self, statuses: list[int]) -> None:
        self._statuses = statuses
        self.asked = 0
        self.paths: list[str] = []
        self.waited: list[float] = []

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        status = self._statuses[min(self.asked, len(self._statuses) - 1)]
        self.asked += 1
        self.paths.append(request.url.path)
        self.waited.append(request.extensions["timeout"]["read"])
        if status == HANGS:
            raise httpx2.ReadTimeout("no answer within the wait", request=request)
        if status == DROPS:
            raise httpx2.ConnectError("the connection dropped", request=request)
        body = ANSWER if status == httpx2.codes.OK else {"error": {"code": status}}
        return httpx2.Response(status, json=body, request=request)


@pytest.fixture
def vertex_answering(monkeypatch: pytest.MonkeyPatch) -> Callable[..., Vertex]:
    async def without_waiting(_: float) -> None:
        await REAL_SLEEP(0)

    signed_in = Credentials("token")  # type: ignore[no-untyped-call, unused-ignore]
    monkeypatch.setattr(google.auth, "default", lambda **_: (signed_in, "a-project"))
    monkeypatch.setattr(asyncio, "sleep", without_waiting)

    def answering(*statuses: int) -> Vertex:
        vertex = Vertex(list(statuses))
        monkeypatch.setattr(
            httpx2.AsyncHTTPTransport, "handle_async_request", vertex.handle_async_request
        )
        return vertex

    return answering


async def ask() -> str:
    model = VertexModel.connected(
        project="a-project",
        location="europe-west1",
        retries=Retries(ATTEMPTS, EACH_ATTEMPT, timedelta(seconds=2), timedelta(seconds=8)),
    ).choosing(fixed({ModelTier.fast: ModelChoice(CHOSEN)}))
    prompt = Prompt(PipelineStep.routing, "say what was eaten", "v1", utterance="lunch")
    return (await model.complete(prompt, schema=Said, tier=ModelTier.fast)).value.said


@pytest.mark.anyio
async def test_a_busy_chosen_model_is_asked_again_and_its_answer_kept(
    vertex_answering: Callable[..., Vertex],
) -> None:
    vertex = vertex_answering(429, 200)

    assert await ask() == "a meal"
    assert vertex.asked == 2
    assert all(path.endswith(f"/models/{CHOSEN}:generateContent") for path in vertex.paths)


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("status", "asked"),
    [(503, ATTEMPTS), (400, 1)],
    ids=["unavailable on every attempt", "a request the model refuses"],
)
async def test_the_model_is_given_up_on_after_the_attempts_or_at_once_when_refused(
    vertex_answering: Callable[..., Vertex], status: int, asked: int
) -> None:
    vertex = vertex_answering(status)

    with pytest.raises(ModelUnavailableError):
        await ask()
    assert vertex.asked == asked


@pytest.mark.anyio
async def test_a_model_that_never_answers_is_given_up_on_after_each_attempt_times_out(
    vertex_answering: Callable[..., Vertex],
) -> None:
    vertex = vertex_answering(HANGS)

    with pytest.raises(ModelUnavailableError) as given_up:
        await ask()

    assert given_up.value.because is Unavailability.timed_out
    assert vertex.waited == [EACH_ATTEMPT.total_seconds()] * ATTEMPTS


@pytest.mark.anyio
async def test_a_dropped_connection_is_a_refusal_the_caller_can_name(
    vertex_answering: Callable[..., Vertex],
) -> None:
    vertex_answering(DROPS)

    with pytest.raises(ModelUnavailableError) as dropped:
        await ask()

    assert dropped.value.because is Unavailability.provider_refused


@pytest.mark.anyio
async def test_a_connection_lost_while_signing_in_is_a_refusal_the_caller_can_name(
    vertex_answering: Callable[..., Vertex], monkeypatch: pytest.MonkeyPatch
) -> None:
    def dropping(*_: object) -> None:
        raise SignInTransportError("the connection dropped")  # type: ignore[no-untyped-call, unused-ignore]

    vertex_answering(httpx2.codes.OK)
    monkeypatch.setattr(Credentials, "expired", True)
    monkeypatch.setattr(Credentials, "refresh", dropping)

    with pytest.raises(ModelUnavailableError) as dropped:
        await ask()

    assert dropped.value.because is Unavailability.provider_refused
