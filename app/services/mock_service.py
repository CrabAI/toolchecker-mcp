from datetime import datetime
from typing import List
import random

from app.models import (
    TCExtractInput,
    TCExtractOutput,
    TCSourcesInput,
    TCSourcesOutput,
    TCReportInput,
    TCReportOutput,
    ComparisonSpec,
    Source,
    Report,
    Coverage,
    Claim,
    Evidence,
    SourceReference,
)
from app.utils import get_logger


logger = get_logger(__name__)


class MockService:
    """Mock service for development without Core API."""

    @staticmethod
    async def extract(
        input_data: TCExtractInput,
        request_id: str
    ) -> TCExtractOutput:
        """
        Mock extract endpoint.

        Generates dummy comparison spec based on query.
        """
        logger.info(f"Mock extract called", extra={"request_id": request_id})

        # Extract tool names from query (simple heuristic)
        query_lower = input_data.query.lower()
        tools = []

        tool_keywords = {
            "chatgpt": "ChatGPT",
            "claude": "Claude",
            "gemini": "Gemini",
            "copilot": "GitHub Copilot",
            "cursor": "Cursor",
            "notion": "Notion AI",
            "jasper": "Jasper",
            "midjourney": "Midjourney",
            "stable diffusion": "Stable Diffusion",
        }

        for keyword, tool_name in tool_keywords.items():
            if keyword in query_lower:
                tools.append(tool_name)

        if not tools:
            tools = ["ChatGPT", "Claude", "Gemini"]

        comparison_spec = ComparisonSpec(
            tools=tools,
            decision_criteria=[
                "Pricing and cost-effectiveness",
                "Feature set and capabilities",
                "Integration options",
                "Performance and speed",
                "User experience and ease of use",
                "Data privacy and security",
            ],
            followup_questions=[
                "What is your primary use case?",
                "What is your budget range?",
                "Do you need API access?",
                "Is data privacy a critical concern?",
            ],
            assumptions=[
                "Comparing latest available versions",
                "Assuming English language usage",
                "Focus on general business use cases",
                f"Budget constraint: {input_data.context.constraints.budget or 'not specified'}",
            ]
        )

        return TCExtractOutput(comparison_spec=comparison_spec)

    @staticmethod
    async def sources(
        input_data: TCSourcesInput,
        request_id: str
    ) -> TCSourcesOutput:
        """
        Mock sources endpoint.

        Generates dummy sources for the comparison spec.
        """
        logger.info(f"Mock sources called", extra={"request_id": request_id})

        sources: List[Source] = []
        now = datetime.utcnow().isoformat() + "Z"

        for tool in input_data.comparison_spec.tools[:3]:  # Limit to 3 tools for mock
            # Official site
            sources.append(Source(
                title=f"{tool} Official Website",
                url=f"https://{tool.lower().replace(' ', '')}.example.com",
                publisher=tool,
                type="official",
                accessed_at=now,
                excerpt=f"Official information about {tool} features and capabilities.",
                relevance=0.95,
                notes="Primary source"
            ))

            # Pricing
            sources.append(Source(
                title=f"{tool} Pricing",
                url=f"https://{tool.lower().replace(' ', '')}.example.com/pricing",
                publisher=tool,
                type="pricing",
                accessed_at=now,
                excerpt=f"Pricing plans for {tool} starting from $X/month.",
                relevance=0.90,
            ))

            # Docs
            sources.append(Source(
                title=f"{tool} Documentation",
                url=f"https://docs.{tool.lower().replace(' ', '')}.example.com",
                publisher=tool,
                type="docs",
                accessed_at=now,
                excerpt=f"Technical documentation for {tool} API and features.",
                relevance=0.85,
            ))

        # Add some reviews
        sources.append(Source(
            title="AI Tools Comparison 2026",
            url="https://techreview.example.com/ai-tools-2026",
            publisher="Tech Review",
            type="review",
            accessed_at=now,
            excerpt="Comprehensive review of leading AI tools in 2026.",
            relevance=0.80,
        ))

        # Add benchmark
        sources.append(Source(
            title="AI Performance Benchmarks",
            url="https://benchmark.example.com/ai-tools",
            publisher="Benchmark Institute",
            type="benchmark",
            accessed_at=now,
            excerpt="Independent performance benchmarks for AI tools.",
            relevance=0.88,
        ))

        coverage = Coverage(
            criteria_covered=input_data.comparison_spec.decision_criteria[:4],
            missing=input_data.comparison_spec.decision_criteria[4:]
        )

        return TCSourcesOutput(sources=sources, coverage=coverage)

    @staticmethod
    async def report(
        input_data: TCReportInput,
        request_id: str
    ) -> TCReportOutput:
        """
        Mock report endpoint.

        Generates dummy report based on comparison spec and sources.
        """
        logger.info(f"Mock report called", extra={"request_id": request_id})

        tools = input_data.comparison_spec.tools
        now = datetime.utcnow().isoformat() + "Z"

        # Generate comparison table (markdown)
        table_header = f"| Feature | {' | '.join(tools)} |"
        table_separator = "|" + "|".join(["---"] * (len(tools) + 1)) + "|"
        table_rows = [
            f"| Pricing | {' | '.join(['$20/mo'] * len(tools))} |",
            f"| API Access | {' | '.join(['Yes'] * len(tools))} |",
            f"| Context Window | {' | '.join(['128K'] * len(tools))} |",
            f"| Multimodal | {' | '.join(['Yes'] * len(tools))} |",
        ]
        comparison_table = "\n".join([table_header, table_separator] + table_rows)

        # Generate claims
        claims = []
        for tool in tools[:2]:  # Limit to 2 tools for mock
            source = input_data.sources[0] if input_data.sources else None
            if source:
                claims.append(Claim(
                    claim=f"{tool} offers competitive pricing with enterprise features",
                    evidence=Evidence(
                        url=source.url,
                        excerpt=source.excerpt
                    ),
                    confidence="high"
                ))

        report = Report(
            title=f"Comparison Report: {' vs '.join(tools)}",
            version="TC v0.1",
            created_at=now,
            summary_5lines=[
                f"Compared {len(tools)} AI tools across {len(input_data.comparison_spec.decision_criteria)} criteria",
                "All tools offer similar core capabilities with different pricing models",
                "Enterprise features vary significantly across providers",
                "Data privacy policies differ, requires careful evaluation",
                "Recommend trial period before commitment"
            ],
            comparison_table=comparison_table,
            claims=claims,
            risks=[
                "Pricing may change without notice",
                "Feature availability varies by region",
                "API rate limits may affect production usage",
                "Data retention policies differ significantly"
            ],
            decision_guide=[
                "1. Determine your primary use case and required features",
                "2. Evaluate pricing based on expected usage volume",
                "3. Review data privacy and compliance requirements",
                "4. Test with small pilot before full deployment",
                "5. Consider integration requirements with existing tools"
            ],
            sources_list=[
                SourceReference(url=s.url, accessed_at=s.accessed_at)
                for s in input_data.sources[:10]  # Limit to 10 sources
            ]
        )

        # Generate markdown
        rendered_markdown = MockService._generate_markdown(report)

        return TCReportOutput(report=report, rendered_markdown=rendered_markdown)

    @staticmethod
    def _generate_markdown(report: Report) -> str:
        """Generate Notion-friendly markdown from report."""
        md_lines = [
            f"# {report.title}",
            "",
            f"**Version:** {report.version}  ",
            f"**Created:** {report.created_at}",
            "",
            "## Executive Summary",
            "",
        ]

        for line in report.summary_5lines:
            md_lines.append(f"- {line}")

        md_lines.extend([
            "",
            "## Comparison Table",
            "",
            report.comparison_table,
            "",
            "## Key Claims & Evidence",
            "",
        ])

        for i, claim in enumerate(report.claims, 1):
            md_lines.extend([
                f"### {i}. {claim.claim}",
                "",
                f"**Confidence:** {claim.confidence.upper()}  ",
                f"**Source:** [{claim.evidence.url}]({claim.evidence.url})  ",
                f"**Evidence:** {claim.evidence.excerpt}",
                "",
            ])

        md_lines.extend([
            "## Risks & Considerations",
            "",
        ])

        for risk in report.risks:
            md_lines.append(f"- {risk}")

        md_lines.extend([
            "",
            "## Decision Guide",
            "",
        ])

        for guide in report.decision_guide:
            md_lines.append(f"{guide}")

        md_lines.extend([
            "",
            "## Sources",
            "",
        ])

        for i, source in enumerate(report.sources_list, 1):
            md_lines.append(f"{i}. [{source.url}]({source.url}) (accessed {source.accessed_at})")

        md_lines.append("")

        return "\n".join(md_lines)
