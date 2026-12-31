import pytest


@pytest.mark.parametrize("reply, expected", [
    ("Your refund cleared.", "I couldn't verify the refund status."),
    ("Your refund is pending.", "Your refund is pending."),
])
def test_lookup_runs_before_final_output_gate(reply, expected):
    pytest.importorskip("langchain")
    from examples.langchain_tool_gate import check_refund

    assert check_refund(reply) == expected
