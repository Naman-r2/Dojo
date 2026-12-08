"""The LangGraph pipelines, run against a scripted stand-in for the chat model."""
import json

import pytest
from langchain_core.messages import AIMessage

from services.agents import challenge_graph, evaluation_graph
from services.agents.challenge_graph import AcceptanceCase, AcceptanceSuite, generate_challenge
from services.agents.evaluation_graph import CaseResult, Review, evaluate_submission


class FakeStructured:
    def __init__(self, result, calls):
        self.result, self.calls = result, calls

    async def ainvoke(self, messages):
        self.calls.append(messages)
        return self.result

    def with_retry(self, **kwargs):
        return self


class FakeLLM:
    """Answers free-text calls from a system-prompt lookup and structured calls by schema."""

    def __init__(self, text_by_system=None, structured_by_schema=None):
        self.text_by_system = text_by_system or {}
        self.structured_by_schema = structured_by_schema or {}
        self.calls = []

    async def ainvoke(self, messages):
        self.calls.append(messages)
        return AIMessage(content=self.text_by_system[messages[0].content])

    def with_structured_output(self, schema, **kwargs):
        return FakeStructured(self.structured_by_schema[schema], self.calls)


async def test_challenge_graph_produces_statement_breakdown_and_testcases(monkeypatch):
    suite = AcceptanceSuite(test_cases=[AcceptanceCase(name="t1", description="d", steps="s", expected="e")])
    llm = FakeLLM(
        text_by_system={
            challenge_graph.STATEMENT_SYSTEM: "# URL shortener\nBuild it.",
            challenge_graph.BREAKDOWN_SYSTEM: "1. POST /shorten",
        },
        structured_by_schema={AcceptanceSuite: suite},
    )
    monkeypatch.setattr(challenge_graph, "get_llm", lambda: llm)

    result = await generate_challenge("URL shortener", "Easy")

    assert result["problem_statement"] == "# URL shortener\nBuild it."
    assert result["breakdown"] == "1. POST /shorten"
    assert json.loads(result["testcases"]) == [{"name": "t1", "description": "d", "steps": "s", "expected": "e"}]
    # the statement is what the two downstream nodes were given
    downstream_inputs = [call[1].content for call in llm.calls[1:]]
    assert downstream_inputs == ["# URL shortener\nBuild it."] * 2


async def test_challenge_graph_rejects_empty_statement(monkeypatch):
    llm = FakeLLM(text_by_system={challenge_graph.STATEMENT_SYSTEM: "   "})
    monkeypatch.setattr(challenge_graph, "get_llm", lambda: llm)
    with pytest.raises(ValueError, match="empty problem statement"):
        await generate_challenge("x", "Easy")


async def test_evaluation_score_is_computed_from_case_verdicts(monkeypatch):
    review = Review(
        results=[
            CaseResult(name="a", verdict="pass", reason="ok"),
            CaseResult(name="b", verdict="partial", reason="half"),
            CaseResult(name="c", verdict="fail", reason="missing"),
            CaseResult(name="d", verdict="pass", reason="ok"),
        ],
        summary="Good start.",
    )
    llm = FakeLLM(structured_by_schema={Review: review})
    monkeypatch.setattr(evaluation_graph, "get_llm", lambda: llm)

    result = await evaluate_submission(user_code="print(1)", test_cases="[]")

    assert result["score"] == 62.5  # (1 + 0.5 + 0 + 1) / 4
    assert result["feedback"].startswith("Good start.")
    assert "Test cases passed: 2/4" in result["feedback"]
    assert "- [FAIL] c: missing" in result["feedback"]
    assert "print(1)" in llm.calls[0][1].content


async def test_evaluation_refuses_oversized_submission(monkeypatch):
    monkeypatch.setattr(evaluation_graph, "get_llm", lambda: FakeLLM())
    with pytest.raises(ValueError, match="too large"):
        await evaluate_submission(user_code="x" * (evaluation_graph.MAX_CODE_CHARS + 1), test_cases="[]")


async def test_evaluation_counts_skipped_test_cases_as_failed(monkeypatch):
    review = Review(results=[CaseResult(name="a", verdict="pass", reason="ok")], summary="One checked.")
    monkeypatch.setattr(evaluation_graph, "get_llm", lambda: FakeLLM(structured_by_schema={Review: review}))
    four_cases = json.dumps([{"name": n} for n in "abcd"])

    result = await evaluate_submission(user_code="print(1)", test_cases=four_cases)

    assert result["score"] == 25.0
    assert "Test cases passed: 1/4" in result["feedback"]
