import pytest
from datetime import datetime

from app.services import MockService
from app.models import (
    TCExtractInput,
    TCSourcesInput,
    TCReportInput,
    ExtractContext,
    ComparisonSpec,
    Source,
)


@pytest.mark.asyncio
async def test_mock_extract_returns_valid_output():
    """Test that mock extract returns valid ComparisonSpec."""
    service = MockService()

    input_data = TCExtractInput(
        query="Compare ChatGPT and Claude for content writing",
        context=ExtractContext(
            use_case="tool_comparison",
            output_format="notion_1page"
        )
    )

    result = await service.extract(input_data, request_id="test_001")

    # Verify structure
    assert result.comparison_spec is not None
    assert isinstance(result.comparison_spec.tools, list)
    assert len(result.comparison_spec.tools) > 0
    assert isinstance(result.comparison_spec.decision_criteria, list)
    assert len(result.comparison_spec.decision_criteria) > 0

    # Verify it detected tools from query
    tools_lower = [t.lower() for t in result.comparison_spec.tools]
    assert any("chatgpt" in t for t in tools_lower) or any("claude" in t for t in tools_lower)


@pytest.mark.asyncio
async def test_mock_sources_returns_valid_sources():
    """Test that mock sources returns valid sources array with schema compliance."""
    service = MockService()

    comparison_spec = ComparisonSpec(
        tools=["ChatGPT", "Claude"],
        decision_criteria=["Pricing", "Features"],
        followup_questions=["What is your budget?"],
        assumptions=["Latest versions"]
    )

    input_data = TCSourcesInput(
        comparison_spec=comparison_spec,
        source_policy="official_first"
    )

    result = await service.sources(input_data, request_id="test_002")

    # Verify structure
    assert result.sources is not None
    assert isinstance(result.sources, list)
    assert len(result.sources) > 0

    # Verify source schema
    for source in result.sources:
        assert isinstance(source, Source)
        assert source.title is not None
        assert source.url is not None
        assert source.type in ["official", "docs", "pricing", "policy", "benchmark", "news", "review"]
        assert 0.0 <= source.relevance <= 1.0
        # Verify accessed_at is valid ISO datetime
        datetime.fromisoformat(source.accessed_at.replace("Z", "+00:00"))

    # Verify coverage
    assert result.coverage is not None
    assert isinstance(result.coverage.criteria_covered, list)
    assert isinstance(result.coverage.missing, list)


@pytest.mark.asyncio
async def test_mock_report_generates_markdown():
    """Test that mock report generates rendered_markdown output."""
    service = MockService()

    comparison_spec = ComparisonSpec(
        tools=["ChatGPT", "Claude", "Gemini"],
        decision_criteria=["Pricing", "Features", "Performance"],
        followup_questions=[],
        assumptions=["2026 versions"]
    )

    sources = [
        Source(
            title="ChatGPT Official",
            url="https://chatgpt.example.com",
            publisher="OpenAI",
            type="official",
            accessed_at=datetime.utcnow().isoformat() + "Z",
            excerpt="ChatGPT is an AI assistant",
            relevance=0.95
        ),
        Source(
            title="Claude Documentation",
            url="https://claude.example.com/docs",
            publisher="Anthropic",
            type="docs",
            accessed_at=datetime.utcnow().isoformat() + "Z",
            excerpt="Claude API documentation",
            relevance=0.90
        )
    ]

    input_data = TCReportInput(
        comparison_spec=comparison_spec,
        sources=sources,
        report_style="notion_1page"
    )

    result = await service.report(input_data, request_id="test_003")

    # Verify report structure
    assert result.report is not None
    assert result.report.title is not None
    assert result.report.version == "TC v0.1"
    assert len(result.report.summary_5lines) >= 1
    assert len(result.report.summary_5lines) <= 5
    assert result.report.comparison_table is not None

    # Verify markdown generation
    assert result.rendered_markdown is not None
    assert isinstance(result.rendered_markdown, str)
    assert len(result.rendered_markdown) > 0

    # Verify markdown contains key sections
    markdown = result.rendered_markdown
    assert "# " in markdown  # Title
    assert "## Executive Summary" in markdown
    assert "## Comparison Table" in markdown
    assert "## Sources" in markdown

    # Verify tools are mentioned
    for tool in comparison_spec.tools:
        assert tool in markdown
