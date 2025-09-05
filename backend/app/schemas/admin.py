from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    token: str
    expires_in: int

class UserInfo(BaseModel):
    id: int
    username: str
    role: str
    created_at: datetime

class ModelCreate(BaseModel):
    name: str
    type: str  # 'text' | 'media'
    display_name: Optional[str] = None
    is_active: bool = True

class ModelUpdate(BaseModel):
    display_name: Optional[str] = None
    is_active: Optional[bool] = None

class ModelResponse(BaseModel):
    id: int
    name: str
    type: str
    display_name: Optional[str]
    is_active: bool
    created_at: datetime

class GroupCreate(BaseModel):
    name: str
    provider: Optional[str] = None
    display_name: Optional[str] = None
    is_active: bool = True

class GroupUpdate(BaseModel):
    provider: Optional[str] = None
    display_name: Optional[str] = None
    is_active: Optional[bool] = None

class GroupResponse(BaseModel):
    id: int
    name: str
    provider: Optional[str]
    display_name: Optional[str]
    is_active: bool
    created_at: datetime

class ThresholdCreate(BaseModel):
    model_id: Optional[int] = None
    group_id: Optional[int] = None
    metric: str  # 'tps' | 'duration_ms' | 'success_rate'
    warn: Optional[float] = None
    incident: Optional[float] = None
    compare_op: str = '<='

class ThresholdUpdate(BaseModel):
    warn: Optional[float] = None
    incident: Optional[float] = None
    compare_op: Optional[str] = None

class ThresholdResponse(BaseModel):
    id: int
    model_id: Optional[int]
    group_id: Optional[int]
    metric: str
    warn: Optional[float]
    incident: Optional[float]
    compare_op: str

class DataSourceCreate(BaseModel):
    name: str
    db_type: str = 'mysql'
    host: str
    port: int = 3306
    database: str
    username: str
    password: str
    options_json: Dict = {}
    is_active: bool = True

class DataSourceUpdate(BaseModel):
    host: Optional[str] = None
    port: Optional[int] = None
    database: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    options_json: Optional[Dict] = None
    is_active: Optional[bool] = None

class DataSourceResponse(BaseModel):
    id: int
    name: str
    db_type: str
    host: str
    port: int
    database: str
    username: str
    options_json: Dict
    is_active: bool
    created_at: datetime

class DataSourceTestResponse(BaseModel):
    ok: bool
    message: str

class ConfigResponse(BaseModel):
    models: List[ModelResponse]
    groups: List[GroupResponse]
    thresholds: List[ThresholdResponse]
    data_sources: List[DataSourceResponse]