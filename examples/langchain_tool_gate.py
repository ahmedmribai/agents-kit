"""Run a tool through the LangChain output gate without a model account."""

import argparse
from uuid import uuid4

from langchain.agents import create_agent
from langchain.messages import AIMessage
from langchain.tools import tool
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel

from agents_kit.integrations.langchain import build_output_gate_middleware

PENDING = "Your refund is pending."
BLOCKED = "I couldn't verify the refund status."


class ScriptedChat(FakeMessagesListChatModel):
    def bind_tools(self, tools, **kwargs):
        # The first scripted message already contains the tool call.
        return self


def check_refund(reply, run=None):
    steps = []

    @tool
    def refund_status() -> str:
        """Look up the refund on the example order."""
        steps.append("lookup")
        if run is not None:
            run.emit("lookup", "tool.completed", {"name": "refund_status"})
        return "pending"

    def matches_status(text):
        steps.append(("gate", text))
        return text == PENDING

    model = ScriptedChat(responses=[
        AIMessage(content="", tool_calls=[
            {"name": "refund_status", "args": {}, "id": "lookup-1"}
        ]),
        AIMessage(content=reply),
    ])
    gate = build_output_gate_middleware([matches_status], blocked_message=BLOCKED)
    agent = create_agent(model=model, tools=[refund_status], middleware=[gate])
    result = agent.invoke({"messages": [{"role": "user", "content": "Has my refund cleared?"}]})
    visible = result["messages"][-1].content
    assert steps == ["lookup", ("gate", reply)], steps
    if run is not None:
        run.emit("gate", "output.checked", {"blocked": visible == BLOCKED})
    return visible


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", action="store_true", help="Save the blocked case to local Hexagon")
    args = parser.parse_args()
    run = None
    if args.record:
        from hexagon import Hexagon

        run = Hexagon.local().track("refund-check", uuid4().hex)
        run.claim()
        print("Run ID:", run.id)
    rejected = check_refund("Your refund cleared.", run)
    assert rejected == BLOCKED
    if run is not None:
        run.finish()
    accepted = check_refund(PENDING)
    assert accepted == PENDING
    print(rejected)
    print(accepted)
