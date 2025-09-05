from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

class MetricsData(BaseModel):
    success_rate: Optional[float] = None
    tps_avg: Optional[float] = None
    tps_p90: Optional[float] = None
    duration_p50_ms: Optional[float] = None
    duration_p90_ms: Optional[float] = None
    use_time_p50_ms: Optional[float] = None
    use_time_p90_ms: Optional[float] = None

class LatestSnapshot(BaseModel):
    snapshot_time: datetime
    status_overall: str
    no_data_copied: bool
    request_count: Optional[int] = None
    success_count: Optional[int] = None
    metrics: MetricsData

class ModelInfo(BaseModel):
    id: int
    name: str
    display_name: str
    type: str

class ModelSummary(ModelInfo):
    default_group_id: Optional[int]
    latest: Optional[LatestSnapshot]

class ModelListResponse(BaseModel):
    models: List[ModelSummary]

class GroupLatest(BaseModel):
    group_id: int
    group_name: str
    latest: Optional[LatestSnapshot]

class ModelDetailResponse(BaseModel):
    model: ModelInfo
    groups: List[GroupLatest]

class TimeSeriesPoint(BaseModel):
    t: datetime
    request_count: int
    success_count: int
    status_overall: str
    no_data_copied: bool
    metrics: MetricsData

class TimeSeriesMeta(BaseModel):
    interval: str
    missing: bool

class TimeSeriesResponse(BaseModel):
    points: List[TimeSeriesPoint]
    meta: TimeSeriesMeta