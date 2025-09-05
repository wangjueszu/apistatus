from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from typing import List, Optional
from datetime import datetime, timedelta
import csv
import io
from fastapi.responses import StreamingResponse

from ..models.base import get_db
from ..models.models import Model, ModelGroup, AggSnapshot
from ..schemas.public import ModelListResponse, ModelDetailResponse, TimeSeriesResponse

router = APIRouter(prefix="/api/public", tags=["public"])

@router.get("/models", response_model=ModelListResponse)
async def get_models(db: Session = Depends(get_db)):
    """Get all models with their default group's latest status"""
    
    models = db.query(Model).filter(Model.is_active == True).all()
    
    model_list = []
    for model in models:
        # Get the first active group as default (you may want to add a default_group_id field)
        default_group = None
        if model.groups:
            default_group = next((g for g in model.groups if g.is_active), None)
        
        latest_snapshot = None
        if default_group:
            # Get latest snapshot for this model+group
            latest_snapshot = db.query(AggSnapshot).filter(
                AggSnapshot.model_id == model.id,
                AggSnapshot.group_id == default_group.id
            ).order_by(desc(AggSnapshot.snapshot_time)).first()
        
        latest_data = None
        if latest_snapshot:
            # Build metrics based on model type
            if model.type == 'text':
                metrics = {
                    'success_rate': latest_snapshot.success_rate,
                    'tps_avg': latest_snapshot.tps_avg,
                    'tps_p90': latest_snapshot.tps_p90,
                    'use_time_p50_ms': latest_snapshot.use_time_p50_ms,
                    'use_time_p90_ms': latest_snapshot.use_time_p90_ms
                }
            else:  # media
                metrics = {
                    'success_rate': latest_snapshot.success_rate,
                    'duration_p50_ms': latest_snapshot.duration_p50_ms,
                    'duration_p90_ms': latest_snapshot.duration_p90_ms
                }
            
            latest_data = {
                'snapshot_time': latest_snapshot.snapshot_time,
                'status_overall': latest_snapshot.status_overall,
                'no_data_copied': latest_snapshot.no_data_copied,
                'metrics': metrics
            }
        
        model_list.append({
            'id': model.id,
            'name': model.name,
            'display_name': model.display_name or model.name,
            'type': model.type,
            'default_group_id': default_group.id if default_group else None,
            'latest': latest_data
        })
    
    return {'models': model_list}

@router.get("/models/{model_id}/latest", response_model=ModelDetailResponse)
async def get_model_latest(model_id: int, db: Session = Depends(get_db)):
    """Get latest snapshots for all groups of a model"""
    
    model = db.query(Model).filter(Model.id == model_id, Model.is_active == True).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    
    groups_data = []
    for group in model.groups:
        if not group.is_active:
            continue
            
        # Get latest snapshot for this model+group
        latest_snapshot = db.query(AggSnapshot).filter(
            AggSnapshot.model_id == model.id,
            AggSnapshot.group_id == group.id
        ).order_by(desc(AggSnapshot.snapshot_time)).first()
        
        latest_data = None
        if latest_snapshot:
            # Build metrics based on model type
            if model.type == 'text':
                metrics = {
                    'success_rate': latest_snapshot.success_rate,
                    'tps_avg': latest_snapshot.tps_avg,
                    'tps_p90': latest_snapshot.tps_p90,
                    'use_time_p50_ms': latest_snapshot.use_time_p50_ms,
                    'use_time_p90_ms': latest_snapshot.use_time_p90_ms
                }
            else:  # media
                metrics = {
                    'success_rate': latest_snapshot.success_rate,
                    'duration_p50_ms': latest_snapshot.duration_p50_ms,
                    'duration_p90_ms': latest_snapshot.duration_p90_ms
                }
            
            latest_data = {
                'snapshot_time': latest_snapshot.snapshot_time,
                'status_overall': latest_snapshot.status_overall,
                'no_data_copied': latest_snapshot.no_data_copied,
                'request_count': latest_snapshot.request_count,
                'success_count': latest_snapshot.success_count,
                'metrics': metrics
            }
        
        groups_data.append({
            'group_id': group.id,
            'group_name': group.display_name or group.name,
            'latest': latest_data
        })
    
    return {
        'model': {
            'id': model.id,
            'name': model.name,
            'display_name': model.display_name or model.name,
            'type': model.type
        },
        'groups': groups_data
    }

@router.get("/models/{model_id}/groups/{group_id}/series", response_model=TimeSeriesResponse)
async def get_time_series(
    model_id: int,
    group_id: int,
    from_time: Optional[str] = Query(None, alias='from'),
    to_time: Optional[str] = Query(None, alias='to'),
    interval: str = Query('30m'),
    db: Session = Depends(get_db)
):
    """Get time series data for a model+group"""
    
    model = db.query(Model).filter(Model.id == model_id).first()
    group = db.query(ModelGroup).filter(ModelGroup.id == group_id).first()
    
    if not model or not group:
        raise HTTPException(status_code=404, detail="Model or group not found")
    
    # Parse time range
    if not from_time:
        from_dt = datetime.utcnow() - timedelta(hours=24)  # Default: last 24h
    else:
        from_dt = datetime.fromisoformat(from_time.replace('Z', '+00:00'))
    
    if not to_time:
        to_dt = datetime.utcnow()
    else:
        to_dt = datetime.fromisoformat(to_time.replace('Z', '+00:00'))
    
    # Query snapshots in time range
    snapshots = db.query(AggSnapshot).filter(
        and_(
            AggSnapshot.model_id == model_id,
            AggSnapshot.group_id == group_id,
            AggSnapshot.snapshot_time >= from_dt,
            AggSnapshot.snapshot_time <= to_dt
        )
    ).order_by(AggSnapshot.snapshot_time).all()
    
    points = []
    for snapshot in snapshots:
        # Build metrics based on model type
        if model.type == 'text':
            metrics = {
                'success_rate': snapshot.success_rate,
                'tps_avg': snapshot.tps_avg,
                'tps_p90': snapshot.tps_p90,
                'use_time_p50_ms': snapshot.use_time_p50_ms,
                'use_time_p90_ms': snapshot.use_time_p90_ms
            }
        else:  # media
            metrics = {
                'success_rate': snapshot.success_rate,
                'duration_p50_ms': snapshot.duration_p50_ms,
                'duration_p90_ms': snapshot.duration_p90_ms
            }
        
        points.append({
            't': snapshot.snapshot_time,
            'request_count': snapshot.request_count,
            'success_count': snapshot.success_count,
            'status_overall': snapshot.status_overall,
            'no_data_copied': snapshot.no_data_copied,
            'metrics': metrics
        })
    
    return {
        'points': points,
        'meta': {
            'interval': interval,
            'missing': len(points) == 0
        }
    }

@router.get("/export.csv")
async def export_csv(
    model_id: Optional[int] = Query(None),
    group_id: Optional[int] = Query(None),
    from_time: Optional[str] = Query(None, alias='from'),
    to_time: Optional[str] = Query(None, alias='to'),
    db: Session = Depends(get_db)
):
    """Export data as CSV"""
    
    # Build query
    query = db.query(AggSnapshot)
    
    if model_id:
        query = query.filter(AggSnapshot.model_id == model_id)
    if group_id:
        query = query.filter(AggSnapshot.group_id == group_id)
    
    # Parse time range
    if from_time:
        from_dt = datetime.fromisoformat(from_time.replace('Z', '+00:00'))
        query = query.filter(AggSnapshot.snapshot_time >= from_dt)
    
    if to_time:
        to_dt = datetime.fromisoformat(to_time.replace('Z', '+00:00'))
        query = query.filter(AggSnapshot.snapshot_time <= to_dt)
    
    snapshots = query.order_by(AggSnapshot.snapshot_time).all()
    
    # Generate CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        'snapshot_time', 'model_id', 'group_id', 'request_count', 'success_count',
        'success_rate', 'tps_avg', 'tps_p90', 'duration_p50_ms', 'duration_p90_ms',
        'use_time_p50_ms', 'use_time_p90_ms', 'status_overall', 'no_data_copied'
    ])
    
    # Data rows
    for snapshot in snapshots:
        writer.writerow([
            snapshot.snapshot_time.isoformat(),
            snapshot.model_id,
            snapshot.group_id,
            snapshot.request_count,
            snapshot.success_count,
            snapshot.success_rate,
            snapshot.tps_avg,
            snapshot.tps_p90,
            snapshot.duration_p50_ms,
            snapshot.duration_p90_ms,
            snapshot.use_time_p50_ms,
            snapshot.use_time_p90_ms,
            snapshot.status_overall,
            snapshot.no_data_copied
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type='text/csv',
        headers={'Content-Disposition': 'attachment; filename="status_export.csv"'}
    )