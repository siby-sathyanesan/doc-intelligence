import pytest

from app.modules.documents.classify import parse_classification


@pytest.mark.unit
def test_parse_classification_drops_unknown_slugs() -> None:
    summary, slugs = parse_classification(
        'prefix {"summary": "A short note.", "tag_slugs": ["invoice", "nope"]} suffix',
        {"invoice", "contract"},
    )
    assert summary == "A short note."
    assert slugs == ["invoice"]
