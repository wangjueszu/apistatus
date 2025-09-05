from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List
from datetime import timedelta
import pymysql

from ..models.base import get_db
from ..models.models import AdminUser, Model, ModelGroup, Threshold, DataSource, ModelGroupMap
from ..core.auth import authenticate_user, create_access_token, get_current_user, get_password_hash, ACCESS_TOKEN_EXPIRE_MINUTES
from ..schemas.admin import *

router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.post("/login", response_model=LoginResponse)
async def login(login_data: LoginRequest, db: Session = Depends(get_db)):
    """Admin login"""
    user = authenticate_user(db, login_data.username, login_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    
    return {
        "token": access_token,
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }

@router.get("/me", response_model=UserInfo)
async def get_current_user_info(current_user: AdminUser = Depends(get_current_user)):
    """Get current user info"""
    return current_user

@router.get("/config", response_model=ConfigResponse)
async def get_config(
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Get all configuration data"""
    
    models = db.query(Model).all()
    groups = db.query(ModelGroup).all()
    thresholds = db.query(Threshold).all()
    data_sources = db.query(DataSource).all()
    
    return {
        "models": models,
        "groups": groups,
        "thresholds": thresholds,
        "data_sources": [
            {
                **ds.__dict__,
                "password_enc": "***"  # Don't expose password
            }
            for ds in data_sources
        ]
    }

# Model management
@router.post("/models", response_model=ModelResponse)
async def create_model(
    model_data: ModelCreate,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Create a new model"""
    
    # Check if model name already exists
    existing = db.query(Model).filter(Model.name == model_data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Model name already exists")
    
    model = Model(**model_data.dict())
    db.add(model)
    db.commit()
    db.refresh(model)
    
    return model

@router.patch("/models/{model_id}", response_model=ModelResponse)
async def update_model(
    model_id: int,
    model_data: ModelUpdate,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Update a model"""
    
    model = db.query(Model).filter(Model.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    
    for field, value in model_data.dict(exclude_unset=True).items():
        setattr(model, field, value)
    
    db.commit()
    db.refresh(model)
    
    return model

@router.delete("/models/{model_id}")
async def delete_model(
    model_id: int,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Delete a model"""
    
    model = db.query(Model).filter(Model.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    
    db.delete(model)
    db.commit()
    
    return {"ok": True}

# Group management
@router.post("/groups", response_model=GroupResponse)
async def create_group(
    group_data: GroupCreate,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Create a new group"""
    
    existing = db.query(ModelGroup).filter(ModelGroup.name == group_data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Group name already exists")
    
    group = ModelGroup(**group_data.dict())
    db.add(group)
    db.commit()
    db.refresh(group)
    
    return group

@router.patch("/groups/{group_id}", response_model=GroupResponse)
async def update_group(
    group_id: int,
    group_data: GroupUpdate,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Update a group"""
    
    group = db.query(ModelGroup).filter(ModelGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    for field, value in group_data.dict(exclude_unset=True).items():
        setattr(group, field, value)
    
    db.commit()
    db.refresh(group)
    
    return group

@router.delete("/groups/{group_id}")
async def delete_group(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Delete a group"""
    
    group = db.query(ModelGroup).filter(ModelGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    db.delete(group)
    db.commit()
    
    return {"ok": True}

# Threshold management
@router.post("/thresholds", response_model=ThresholdResponse)
async def create_threshold(
    threshold_data: ThresholdCreate,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Create a new threshold"""
    
    threshold = Threshold(**threshold_data.dict())
    db.add(threshold)
    db.commit()
    db.refresh(threshold)
    
    return threshold

@router.patch("/thresholds/{threshold_id}", response_model=ThresholdResponse)
async def update_threshold(
    threshold_id: int,
    threshold_data: ThresholdUpdate,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Update a threshold"""
    
    threshold = db.query(Threshold).filter(Threshold.id == threshold_id).first()
    if not threshold:
        raise HTTPException(status_code=404, detail="Threshold not found")
    
    for field, value in threshold_data.dict(exclude_unset=True).items():
        setattr(threshold, field, value)
    
    db.commit()
    db.refresh(threshold)
    
    return threshold

@router.delete("/thresholds/{threshold_id}")
async def delete_threshold(
    threshold_id: int,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Delete a threshold"""
    
    threshold = db.query(Threshold).filter(Threshold.id == threshold_id).first()
    if not threshold:
        raise HTTPException(status_code=404, detail="Threshold not found")
    
    db.delete(threshold)
    db.commit()
    
    return {"ok": True}

# Data source management
@router.post("/datasources", response_model=DataSourceResponse)
async def create_data_source(
    ds_data: DataSourceCreate,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Create and test a new data source"""
    
    # Test connection first
    try:
        conn = pymysql.connect(
            host=ds_data.host,
            port=ds_data.port,
            user=ds_data.username,
            password=ds_data.password,
            database=ds_data.database,
            connect_timeout=10
        )
        conn.ping()
        conn.close()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Connection test failed: {str(e)}")
    
    # Simple password encryption (in production, use proper KMS)
    ds_dict = ds_data.dict()
    ds_dict['password_enc'] = ds_dict.pop('password')  # TODO: encrypt
    
    data_source = DataSource(**ds_dict)
    db.add(data_source)
    db.commit()
    db.refresh(data_source)
    
    return {
        **data_source.__dict__,
        "password_enc": "***"
    }

@router.post("/datasources/test", response_model=DataSourceTestResponse)
async def test_data_source_connection(
    ds_data: DataSourceCreate,
    current_user: AdminUser = Depends(get_current_user)
):
    """Test data source connection"""
    
    try:
        conn = pymysql.connect(
            host=ds_data.host,
            port=ds_data.port,
            user=ds_data.username,
            password=ds_data.password,
            database=ds_data.database,
            connect_timeout=10
        )
        
        # Test if we can query the logs table
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM logs LIMIT 1")
        cursor.fetchone()
        cursor.close()
        conn.close()
        
        return {"ok": True, "message": "Connection successful"}
        
    except Exception as e:
        return {"ok": False, "message": f"Connection failed: {str(e)}"}

@router.post("/model-groups")
async def assign_model_to_group(
    model_id: int,
    group_id: int,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Assign a model to a group"""
    
    # Check if mapping already exists
    existing = db.query(ModelGroupMap).filter(
        ModelGroupMap.model_id == model_id,
        ModelGroupMap.group_id == group_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Model-group mapping already exists")
    
    mapping = ModelGroupMap(model_id=model_id, group_id=group_id)
    db.add(mapping)
    db.commit()
    
    return {"ok": True}

@router.delete("/model-groups")
async def unassign_model_from_group(
    model_id: int,
    group_id: int,
    db: Session = Depends(get_db),
    current_user: AdminUser = Depends(get_current_user)
):
    """Remove model-group assignment"""
    
    mapping = db.query(ModelGroupMap).filter(
        ModelGroupMap.model_id == model_id,
        ModelGroupMap.group_id == group_id
    ).first()
    
    if not mapping:
        raise HTTPException(status_code=404, detail="Model-group mapping not found")
    
    db.delete(mapping)
    db.commit()
    
    return {"ok": True}