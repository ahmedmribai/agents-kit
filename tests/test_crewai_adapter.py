"""Regression tests for the optional CrewAI adapter's public callable shape."""

import inspect
from typing import Any, get_args, get_origin

from agents_kit.integrations.crewai import build_task_guardrail


def test_task_guardrail_return_annotation_is_runtime_tuple_type():
    """CrewAI inspects get_origin/get_args and does not resolve string annotations."""
    guardrail = build_task_guardrail([lambda output: bool(output)])

    annotation = inspect.signature(guardrail).return_annotation

    # A postponed annotation (a string) is rejected by CrewAI's validator.
    assert not isinstance(annotation, str)
    assert get_origin(annotation) is tuple
    assert get_args(annotation) == (bool, Any)
