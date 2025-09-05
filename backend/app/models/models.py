from sqlalchemy import Column, Integer, BigInteger, String, Boolean, DateTime, Double, Text, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base

class AdminUser(Base):
    __tablename__ = "admin_users"
    
    id = Column(BigInteger, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(16), default='admin')
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class DataSource(Base):
    __tablename__ = "data_sources"
    
    id = Column(BigInteger, primary_key=True, index=True)
    name = Column(String(64), unique=True, nullable=False, index=True)
    db_type = Column(String(16), nullable=False)  # 'mysql'
    host = Column(String(128), nullable=False)
    port = Column(Integer, nullable=False)
    database = Column(String(64), nullable=False)
    username = Column(String(128), nullable=False)
    password_enc = Column(Text, nullable=False)  # encrypted password
    options_json = Column(JSON, default={})
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Model(Base):
    __tablename__ = "models"
    
    id = Column(BigInteger, primary_key=True, index=True)
    name = Column(String(128), nullable=False, unique=True, index=True)  # e.g. 'gpt-4o'
    type = Column(String(16), nullable=False)  # 'text' | 'media'
    display_name = Column(String(128))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    groups = relationship("ModelGroup", secondary="model_group_map", back_populates="models")
    snapshots = relationship("AggSnapshot", back_populates="model")

class ModelGroup(Base):
    __tablename__ = "model_groups"
    
    id = Column(BigInteger, primary_key=True, index=True)
    name = Column(String(128), nullable=False, unique=True, index=True)  # e.g. 'default','微软','OpenAI'
    provider = Column(String(64))  # optional: 'azure','openai'...
    display_name = Column(String(128))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    models = relationship("Model", secondary="model_group_map", back_populates="groups")
    snapshots = relationship("AggSnapshot", back_populates="group")

class ModelGroupMap(Base):
    __tablename__ = "model_group_map"
    
    id = Column(BigInteger, primary_key=True, index=True)
    model_id = Column(BigInteger, ForeignKey('models.id'), nullable=False)
    group_id = Column(BigInteger, ForeignKey('model_groups.id'), nullable=False)
    
    __table_args__ = (UniqueConstraint('model_id', 'group_id', name='_model_group_uc'),)

class Threshold(Base):
    __tablename__ = "thresholds"
    
    id = Column(BigInteger, primary_key=True, index=True)
    model_id = Column(BigInteger, ForeignKey('models.id'), nullable=True)
    group_id = Column(BigInteger, ForeignKey('model_groups.id'), nullable=True)
    metric = Column(String(32), nullable=False)  # 'tps' | 'duration_ms' | 'success_rate'
    warn = Column(Double, nullable=True)  # warning threshold
    incident = Column(Double, nullable=True)  # incident threshold
    compare_op = Column(String(4), nullable=False, default='<=')  # '<=' or '>='
    
    __table_args__ = (UniqueConstraint('model_id', 'group_id', 'metric', name='_threshold_uc'),)

class AggSnapshot(Base):
    __tablename__ = "agg_snapshots"
    
    id = Column(BigInteger, primary_key=True, index=True)
    snapshot_time = Column(DateTime(timezone=True), nullable=False, index=True)  # aligned to 00/30 minutes
    model_id = Column(BigInteger, ForeignKey('models.id'), nullable=False)
    group_id = Column(BigInteger, ForeignKey('model_groups.id'), nullable=False)
    
    # General metrics
    request_count = Column(BigInteger, nullable=False)
    success_count = Column(BigInteger, nullable=False)
    success_rate = Column(Double)  # success_count / request_count
    
    # Text model metrics - throughput (tokens/s)
    tps_avg = Column(Double, nullable=True)  # avg(completion_tokens/use_time_s)
    tps_p90 = Column(Double, nullable=True)
    
    # Media model metrics - completion time (ms)
    duration_p50_ms = Column(Double, nullable=True)
    duration_p90_ms = Column(Double, nullable=True)
    
    # General timing
    use_time_p50_ms = Column(Double, nullable=True)
    use_time_p90_ms = Column(Double, nullable=True)
    
    status_overall = Column(String(16))  # 'OK'|'Degraded'|'Incident'
    no_data_copied = Column(Boolean, default=False)  # no new data in this window, copied from previous
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    model = relationship("Model", back_populates="snapshots")
    group = relationship("ModelGroup", back_populates="snapshots")
    
    __table_args__ = (UniqueConstraint('snapshot_time', 'model_id', 'group_id', name='_snapshot_uc'),)

class RawCache(Base):
    __tablename__ = "raw_cache"
    
    id = Column(BigInteger, primary_key=True, index=True)
    source_id = Column(BigInteger, ForeignKey('data_sources.id'), nullable=False)
    remote_id = Column(BigInteger, nullable=True)  # if remote has auto-increment ID
    event_time = Column(DateTime(timezone=True), nullable=False, index=True)
    model_name = Column(String(128), nullable=False, index=True)
    token_group = Column(String(128), nullable=True, index=True)
    prompt_tokens = Column(BigInteger, nullable=True)
    completion_tokens = Column(BigInteger, nullable=True)
    use_time_ms = Column(BigInteger, nullable=True)
    is_success = Column(Boolean, nullable=True)
    http_code = Column(Integer, nullable=True)
    error_code = Column(String(64), nullable=True)
    inserted_at = Column(DateTime(timezone=True), server_default=func.now())