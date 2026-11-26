import pytest

from app.services.tool_validation import validate_arguments

SEARCH_SCHEMA = {
    "type": "object",
    "properties": {
        "query": {"type": "string", "minLength": 1, "maxLength": 100},
        "limit": {"type": "integer", "minimum": 1, "maximum": 50},
    },
    "required": ["query"],
    "additionalProperties": False,
}


def test_tool_arguments_accept_valid_search():
    assert validate_arguments(SEARCH_SCHEMA, {"query": "Swiggy", "limit": 10})["limit"] == 10


@pytest.mark.parametrize("arguments", [
    {"query": ""},
    {"query": "x" * 101},
    {"query": "x", "limit": 0},
    {"query": "x", "limit": 51},
    {"query": "x", "unexpected": True},
])
def test_tool_arguments_reject_invalid_search(arguments):
    with pytest.raises(ValueError):
        validate_arguments(SEARCH_SCHEMA, arguments)


def test_tool_arguments_reject_non_object():
    with pytest.raises(ValueError):
        validate_arguments({"type": "object", "properties": {}}, [])
