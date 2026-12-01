import pytest
from jsonschema import validate
from jsonschema.exceptions import ValidationError


def test_discovered_schema_validation_contract():
    schema = {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}
    validate({"query": "adolescent mental health"}, schema)
    with pytest.raises(ValidationError):
        validate({"wrong": 1}, schema)
