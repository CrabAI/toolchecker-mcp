from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


# ========== TC Extract Models ==========
class Constraints(BaseModel):
    budget: Optional[str] = None
    team_size: Optional[int] = None
    region: Optional[str] = None
    must_have: List[str] = Field(default_factory=list)


class ExtractContext(BaseModel):
    use_case: str = "tool_comparison"
    output_format: str = "notion_1page"
    constraints: Constraints = Field(default_factory=Constraints)


class TCExtractInput(BaseModel):
    query: str = Field(..., min_length=1, max_length=5000)
    context: ExtractContext = Field(default_factory=ExtractContext)


class ComparisonSpec(BaseModel):
    tools: List[str] = Field(default_factory=list)
    decision_criteria: List[str] = Field(default_factory=list)
    followup_questions: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)


class TCExtractOutput(BaseModel):
    comparison_spec: ComparisonSpec


# ========== TC Sources Models ==========
class TCSourcesInput(BaseModel):
    comparison_spec: ComparisonSpec
    source_policy: Literal["official_first", "balanced", "comprehensive"] = "official_first"


class Source(BaseModel):
    title: str
    url: str
    publisher: Optional[str] = None
    type: Literal["official","docs","pricing","policy","benchmark","news","review"]
    accessed_at: str
    excerpt: str
    relevance: float
    notes: Optional[str] = None

    @field_validator("accessed_at")
    @classmethod
    def validate_datetime(cls, v: str) -> str:
        try:
            datetime.fromisoformat(v.replace("Z", "+00:00"))
            return v
        except ValueError:
            raise ValueError("accessed_at must be a valid ISO datetime string")


class Coverage(BaseModel):
    criteria_covered: List[str] = Field(default_factory=list)
    missing: List[str] = Field(default_factory=list)


class TCSourcesOutput(BaseModel):
    sources: List[Source]
    coverage: Coverage


# ========== TC Report Models ==========
class TCReportInput(BaseModel):
    comparison_spec: ComparisonSpec
    sources: List[Source]
    report_style: str = "notion_1page"


class Evidence(BaseModel):
    url: str
    excerpt: str


class Claim(BaseModel):
    claim: str
    evidence: Evidence
    confidence: Literal["high", "medium", "low"]


class SourceReference(BaseModel):
    url: str
    accessed_at: str


class Report(BaseModel):
    title: str
    version: str = "TC v0.1"
    created_at: str
    summary_5lines: List[str] = Field(min_length=1, max_length=5)
    comparison_table: Any  # Can be markdown string or structured data
    claims: List[Claim]
    risks: List[str]
    decision_guide: List[str]
    sources_list: List[SourceReference]


class TCReportOutput(BaseModel):
    report: Report
    rendered_markdown: str


# ========== MCP Protocol Models ==========
class MCPRequest(BaseModel):
    tool: Literal["tc_extract", "tc_sources", "tc_report"]
    arguments: Dict[str, Any]
    request_id: Optional[str] = None


class MCPResponse(BaseModel):
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    request_id: Optional[str] = None
    debug_code: Optional[str] = None


class MCPError(BaseModel):
    error: str
    debug_code: str
    details: Optional[str] = None
