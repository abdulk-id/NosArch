"""config.schema.json must match the schema generated from the config classes."""

from dataclasses import dataclass

from nosarch.definition.user_config import flag
from scripts import config_schema_generator


def test_schema_file_matches_classes() -> None:
    committed: str = config_schema_generator.schema_file_path().read_text(encoding="utf-8")
    assert committed == config_schema_generator.config_schema_text(), (
        "config.schema.json is generated from nosarch/definition/user_config.py. "
        "Run `mise config-schema` to refresh it."
    )


def test_a_true_default_is_in_the_schema() -> None:
    @dataclass
    class Sample:
        enabled: bool = flag("Starts on", default=True)

    assert config_schema_generator.object_schema(Sample)["properties"]["enabled"]["default"] is True
