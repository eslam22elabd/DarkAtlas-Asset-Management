from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class AssetCreate(BaseModel):
    id: str
    type: str
    value: str
    status: str = "active"
    source: str = "scan"
    tags: List[str] = []
    metadata: Dict[str, Any] = Field(default_factory=dict, alias="metadata")
    # The links that can be associated with certain assets
    parent: Optional[str] = None
    covers: Optional[str] = None
    