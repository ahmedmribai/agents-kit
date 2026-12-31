# LangChain / LangGraph output middleware

Agents Kit can run deterministic quality checks after a LangChain agent's model response.
The optional adapter uses LangChain's `after_model` middleware hook and leaves tool-call
messages untouched. On a failed or blocked UNKNOWN result, it adds a deterministic rejection
message and jumps to the graph's end node.

See the official [custom middleware guide](https://docs.langchain.com/oss/python/langchain/middleware/custom)
for hook lifecycle and the `after_model` / `hook_config` APIs.

## Install

```bash
python -m pip install agents-toolkit langchain
```

## Use

```python
from langchain.agents import create_agent
from agents_kit.integrations.langchain import build_output_gate_middleware

def non_empty(text):
    return bool(text.strip())

def within_limit(text):
    return len(text) <= 4000

gate = build_output_gate_middleware(
    [non_empty, within_limit],
    unknown_policy="block",
)

agent = create_agent(
    model="your-provider:your-model",
    tools=[],
    middleware=[gate],
)

result = agent.invoke({"messages": [{"role": "user", "content": "Explain idempotency."}]})
print(result["messages"][-1].content)
```

## Did the lookup run?

From a checkout with the package installed, run
`python examples/langchain_tool_gate.py` (tested on Python 3.12.11 with
LangChain 1.7.1, langchain-core 1.9.8 and LangGraph 1.3.6). The model replies
are scripted. LangChain executes the tool and the middleware. No keys are needed.

The lookup returns pending. The first reply claims the refund cleared, so the
last message becomes "I couldn't verify the refund status." The second reply
matches the pending status and passes. Both calls assert that the lookup ran
exactly once and only the final text reached the validator. Display the last
message to the customer. The rejected text is still in the graph history.

If you already use local Hexagon (Python SDK 0.2.0), add `--record` to inspect
the blocked case after the process exits. In a new Python shell, use the printed
run ID to check which step happened first.

```python
from hexagon import Hexagon

for event in Hexagon.local().external_events("your-run-id")["events"]:
    if event["type"] in {"tool.completed", "output.checked"}:
        print(event["type"], event["data"])
```

The example records a tool name followed by a blocked flag. A recording error
stops the example. Check the saved events before repeating a real operation.

## Scope and safety

This is a final-text output gate. It does not authorize tools, validate tool arguments, or
prevent side effects that occurred before the final response. Use tool-level or pre-execution
authorization for those controls. The adapter blocks UNKNOWN by default; setting
`unknown_policy="allow"` restores pass-through behavior for unavailable validators.

The example checks are illustrative and do not establish factual correctness. Use
application-specific deterministic validators and test the behavior against your pinned
LangChain version.
