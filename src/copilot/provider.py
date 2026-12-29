"""Opt-in pilot for a fixed catalog only. No arbitrary prompt or service data."""

import asyncio
import json
import os
from time import monotonic
from typing import get_args

from src.serving.evidence import Topic, evidence, verify
from . import ledger


def checked(message, expected):
    if message.content or len(message.tool_calls) != 1 or message.invalid_tool_calls:
        return expected, "invalid tool count or text"
    (tool,) = message.tool_calls
    if set(tool["args"]) != {"fact", "citation"}:
        return expected, "invalid fields"
    return verify(expected, {"topic": tool["name"], **tool["args"]})


def pilot(index):
    from .questions import QUESTIONS

    if type(index) is not int or not 0 <= index < len(QUESTIONS):
        raise ValueError("unknown question")
    question, topic = QUESTIONS[index]
    expected = evidence(topic)
    if not os.getenv("DEEPSEEK_API_KEY") or os.getenv("CI"):
        return expected, "offline", None
    if any(
        os.getenv(k)
        for k in (
            "OPENAI_PROXY",
            "OPENAI_API_BASE",
            "LANGCHAIN_TRACING_V2",
            "LANGSMITH_TRACING",
            "OPENAI_BASE_URL",
        )
    ):
        return expected, "unsafe configuration", None

    async def dispatch():
        from langchain_openai import ChatOpenAI
        from langsmith import tracing_context
        import httpx

        with (
            tracing_context(enabled=False),
            httpx.Client(trust_env=False, follow_redirects=False, timeout=45) as http,
        ):
            async with httpx.AsyncClient(
                trust_env=False, follow_redirects=False, timeout=45
            ) as client:
                model = ChatOpenAI(
                    model=ledger.MODEL,
                    api_key=os.environ["DEEPSEEK_API_KEY"],
                    base_url="https://api.deepseek.com",
                    max_retries=0,
                    max_tokens=ledger.MAX_OUTPUT,
                    timeout=45,
                    http_client=http,
                    http_async_client=client,
                    extra_body={"thinking": {"type": "disabled"}},
                )
                tools = [
                    {
                        "type": "function",
                        "function": {
                            "name": name,
                            "description": "Read fictional " + name + " evidence",
                            "parameters": {
                                "type": "object",
                                "properties": {
                                    "fact": {"type": "string"},
                                    "citation": {"type": ["string", "null"]},
                                },
                                "required": ["fact", "citation"],
                                "additionalProperties": False,
                            },
                        },
                    }
                    for name in get_args(Topic)
                ]
                if not ledger.in_window(ledger.now()):
                    raise ValueError
                async with asyncio.timeout(60):
                    return await model.bind_tools(tools).ainvoke(
                        [
                            (
                                "system",
                                "Choose one matching tool. Copy fact and citation exactly. No other text.",
                            ),
                            (
                                "human",
                                question
                                + "\n"
                                + json.dumps(
                                    {
                                        "fact": expected.fact,
                                        "citation": expected.citation,
                                    }
                                ),
                            ),
                        ]
                    )

    try:
        key = ledger.reserve(ledger.PILOT, ledger.now())
    except Exception:
        return expected, "budget unavailable", None
    start = monotonic()
    try:
        message = asyncio.run(dispatch())
        elapsed = int((monotonic() - start) * 1000)
        meta = message.response_metadata
        if meta.get("model_name") not in ledger.ACCEPTED_VERSIONS:
            raise ValueError
        if not ledger.in_window(ledger.now()):
            raise ValueError
        draft, reason = checked(message, expected)
        if elapsed > 30000:
            draft, reason = expected, "timeout"
        cost = ledger.reconcile(ledger.PILOT, key, meta["token_usage"], elapsed, reason)
        return draft, reason, cost
    except Exception:
        try:
            ledger.uncertain(ledger.PILOT, key, int((monotonic() - start) * 1000))
        except Exception:
            pass
        return expected, "provider or usage unavailable", None
