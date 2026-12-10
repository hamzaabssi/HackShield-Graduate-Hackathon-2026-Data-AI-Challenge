from datetime import date, datetime
from pathlib import Path
from typing import Literal, Optional
from pydantic import BaseModel

class Policy(BaseModel):
    policy_id: str
    # A complétera plus tard

class Attachment(BaseModel):
    type: Literal["image", "pdf", "audio", "text"]
    path: Path

class Claim(BaseModel):
    claim_id: str
    policy_id: str
    incident_date: date
    incident_type: str
    description: str
    declared_amount_eur: float
    declared_at: Optional[datetime] = None
    attachments: list[Attachment]
    policy: Optional[Policy] = None

class Evidence(BaseModel):
    evidence_id: str
    source_type: Literal["form", "image", "pdf", "audio", "contract"]
    source_ref: str
    claim: str
    confidence: float
    attributes: dict = {}

class AgentResult(BaseModel):
    agent: str
    status: Literal["ok", "low_quality", "extraction_failed", "skipped"]
    evidences: list[Evidence]
    error: Optional[str] = None
    latency_ms: float

class FraudSignal(BaseModel):
    code: str
    description: str
    weight: float
    evidence_ids: list[str]

class FraudResult(BaseModel):
    score: float
    signals: list[FraudSignal]
    label: Literal["low", "medium", "high", "unknown"]