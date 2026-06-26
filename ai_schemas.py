from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional, Literal, Union


class AssetAnalysisInput(BaseModel):
    id: Optional[str] = None
    type: Optional[str] = None
    value: Optional[str] = None
    status: Optional[str] = None
    source: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AnalyzeRequest(BaseModel):
    mode: Literal["query", "risk", "enrich", "report"]
    question: Optional[str] = None
    asset: Optional[AssetAnalysisInput] = None
    assets: Optional[List[AssetAnalysisInput]] = None
    filters: Optional[Dict[str, Any]] = None


class QueryResponse(BaseModel):
    results: List[Dict[str, Any]] = Field(default_factory=list)


class RiskResponse(BaseModel):
    risk_assessment: str = Field(description="Overall risk assessment")
    summary: str = Field(description="Concise grounded summary")


class EnrichResponse(BaseModel):
    environment: str = Field(description="One of: prod, staging, dev, unknown")
    category: str = Field(description="Short descriptive category")
    criticality: str = Field(description="One of: low, medium, high, critical")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ReportResponse(BaseModel):
    report: str = Field(description="Readable inventory/risk report grounded in the provided data")

class QueryFilters(BaseModel):
    type: Optional[str] = None
    status: Optional[str] = None
    tag: Optional[str] = None
    value_contains: Optional[str] = None
    metadata_contains: Optional[Dict[str, Any]] = None


class QueryModeOutput(BaseModel):
    filters: QueryFilters


AnalyzeResponse = Union[QueryResponse, RiskResponse, EnrichResponse, ReportResponse]