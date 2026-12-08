"""LangGraph pipeline that turns a topic + difficulty into a full challenge.

    START -> write_statement -+-> write_breakdown -+-> END
                              +-> write_testcases -+

The statement is written first; the breakdown and the test cases only depend
on the statement, so those two nodes run in parallel.
"""
import json
from typing import List, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from services.agents.llm import get_llm, message_text, structured


class ChallengeState(TypedDict, total=False):
    topic: str
    difficulty: str
    problem_statement: str
    breakdown: str
    testcases: str  # JSON string: list of test cases


class AcceptanceCase(BaseModel):
    name: str = Field(description="Short identifier, e.g. 'create_item_returns_201'")
    description: str = Field(description="What behaviour this test checks")
    steps: str = Field(description="The request or input to exercise, with concrete values")
    expected: str = Field(description="The exact observable result that counts as a pass")


class AcceptanceSuite(BaseModel):
    test_cases: List[AcceptanceCase]


STATEMENT_SYSTEM = """You write coding challenges for DevDojo, a platform where small groups of \
developers compete on the same project-style problem. Each member gets their own Git repository, \
has about eight hours, and is graded by reading their code against a set of test cases - nothing \
is executed, so the challenge must be gradeable from source alone.

Write one self-contained problem statement in Markdown for the topic and difficulty you are given. \
It should describe a small, realistic thing to build (not a one-function puzzle), state the \
functional requirements precisely enough that two reviewers would agree on whether a solution \
meets them, list the constraints and edge cases that matter, and leave the language and framework \
to the solver unless the topic fixes them. Scale the scope to the difficulty: Easy is a couple of \
hours for a junior developer, Medium needs some design decisions, Hard involves real trade-offs.

Return only the problem statement, starting with a level-1 title."""

BREAKDOWN_SYSTEM = """You are helping developers plan their work on a DevDojo coding challenge. \
Given the problem statement, write a concise Markdown breakdown of what has to be built: the \
components, endpoints or functions involved (with inputs and outputs where the statement defines \
them), and a sensible order to tackle them in. This is sent to participants alongside the \
challenge, so describe what to build without writing the solution code for them."""

TESTCASES_SYSTEM = """You write the acceptance test cases for a DevDojo coding challenge. A \
reviewer will later read a participant's source code and decide, case by case, whether the code \
would satisfy it - so each case must be concrete (real example values, exact expected result) and \
must check a requirement the problem statement actually makes. Cover the main behaviour first, \
then the edge cases and error handling the statement calls out. Aim for 6 to 12 cases."""


async def write_statement(state: ChallengeState) -> ChallengeState:
    response = await get_llm().ainvoke([
        SystemMessage(STATEMENT_SYSTEM),
        HumanMessage(f"Topic: {state['topic']}\nDifficulty: {state['difficulty']}"),
    ])
    statement = message_text(response)
    if not statement:
        raise ValueError("The model returned an empty problem statement.")
    return {"problem_statement": statement}


async def write_breakdown(state: ChallengeState) -> ChallengeState:
    response = await get_llm().ainvoke([
        SystemMessage(BREAKDOWN_SYSTEM),
        HumanMessage(state["problem_statement"]),
    ])
    return {"breakdown": message_text(response)}


async def write_testcases(state: ChallengeState) -> ChallengeState:
    suite: AcceptanceSuite = await structured(get_llm(), AcceptanceSuite).ainvoke([
        SystemMessage(TESTCASES_SYSTEM),
        HumanMessage(state["problem_statement"]),
    ])
    if not suite.test_cases:
        raise ValueError("The model returned no test cases.")
    return {"testcases": json.dumps([case.model_dump() for case in suite.test_cases], indent=2)}


def build_challenge_graph():
    graph = StateGraph(ChallengeState)
    graph.add_node("write_statement", write_statement)
    graph.add_node("write_breakdown", write_breakdown)
    graph.add_node("write_testcases", write_testcases)
    graph.add_edge(START, "write_statement")
    graph.add_edge("write_statement", "write_breakdown")
    graph.add_edge("write_statement", "write_testcases")
    graph.add_edge("write_breakdown", END)
    graph.add_edge("write_testcases", END)
    return graph.compile()


challenge_graph = build_challenge_graph()


async def generate_challenge(topic: str, difficulty: str) -> ChallengeState:
    """Runs the pipeline and returns problem_statement, breakdown and testcases."""
    return await challenge_graph.ainvoke({"topic": topic, "difficulty": difficulty})
