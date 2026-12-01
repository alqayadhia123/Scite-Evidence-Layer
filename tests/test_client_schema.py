import pytest
from jsonschema import validate
from jsonschema.exceptions import ValidationError

from scite_evidence.client import SciteMCPClient


def test_discovered_schema_validation_contract():
    schema = {
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
    }
    validate({"query": "adolescent mental health"}, schema)
    with pytest.raises(ValidationError):
        validate({"wrong": 1}, schema)


def test_client_rejects_invalid_live_tool_arguments():
    schema = {
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
        "additionalProperties": False,
    }
    SciteMCPClient.validate_arguments("search", {"query": "valid"}, schema)
    with pytest.raises(ValueError, match="live schema"):
        SciteMCPClient.validate_arguments("search", {"unknown": 1}, schema)


def test_client_rejects_non_object_arguments():
    with pytest.raises(TypeError, match="JSON object"):
        SciteMCPClient.validate_arguments("search", ["not", "an", "object"], {})
