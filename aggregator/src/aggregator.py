import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'backend'))

from datetime import datetime, timedelta
from typing import Dict, List, Any
import logging
from collections import defaultdict

from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.base import SessionLocal, engine, Base
from app.models.models import Model, ModelGroup, AggSnapshot, ModelGroupMap
from app.core.status_evaluator import StatusEvaluator

from .remote_fetcher import RemoteFetcher
from .metrics_calculator import MetricsCalculator

logger = logging.getLogger(__name__)

class DataAggregator:
    """Main aggregator that processes 30-minute windows"""
    
    def __init__(self):
        self.fetcher = RemoteFetcher()
    
    def align_to_window(self, dt: datetime) -> datetime:
        """Align datetime to 30-minute window boundary (00/30 minutes)"""
        if dt.minute >= 30:
            return dt.replace(minute=30, second=0, microsecond=0)
        else:
            return dt.replace(minute=0, second=0, microsecond=0)
    
    def get_previous_window(self, current_window: datetime) -> datetime:
        """Get the previous 30-minute window"""
        return current_window - timedelta(minutes=30)
    
    def copy_previous_snapshot(self, db: Session, model_id: int, group_id: int, snapshot_time: datetime) -> bool:
        """Copy the previous snapshot if no data in current window"""
        
        # Find the most recent snapshot for this model+group
        previous_snapshot = db.query(AggSnapshot).filter(
            AggSnapshot.model_id == model_id,
            AggSnapshot.group_id == group_id,
            AggSnapshot.snapshot_time < snapshot_time
        ).order_by(AggSnapshot.snapshot_time.desc()).first()
        
        if not previous_snapshot:
            # No previous data, create a placeholder
            placeholder = AggSnapshot(
                snapshot_time=snapshot_time,
                model_id=model_id,
                group_id=group_id,
                request_count=0,
                success_count=0,
                success_rate=None,
                status_overall='Degraded',  # No data = degraded
                no_data_copied=True
            )
            db.add(placeholder)
            logger.info(f"Created placeholder snapshot for model_id={model_id}, group_id={group_id}")
            return True
        
        # Copy previous snapshot with updated timestamp
        copied_snapshot = AggSnapshot(
            snapshot_time=snapshot_time,
            model_id=model_id,
            group_id=group_id,
            request_count=previous_snapshot.request_count,
            success_count=previous_snapshot.success_count,
            success_rate=previous_snapshot.success_rate,
            tps_avg=previous_snapshot.tps_avg,
            tps_p90=previous_snapshot.tps_p90,
            duration_p50_ms=previous_snapshot.duration_p50_ms,
            duration_p90_ms=previous_snapshot.duration_p90_ms,
            use_time_p50_ms=previous_snapshot.use_time_p50_ms,
            use_time_p90_ms=previous_snapshot.use_time_p90_ms,
            status_overall=previous_snapshot.status_overall,
            no_data_copied=True
        )
        
        db.add(copied_snapshot)
        logger.info(f"Copied previous snapshot for model_id={model_id}, group_id={group_id}")
        return True
    
    def process_window(self, window_start: datetime) -> bool:
        """Process a single 30-minute window"""
        
        window_end = window_start + timedelta(minutes=30)
        logger.info(f"Processing window: {window_start} - {window_end}")
        
        try:
            # Fetch raw data from remote
            raw_rows = self.fetcher.fetch_window_data(window_start, window_end)
            
            if not raw_rows:
                logger.info("No raw data found for window")
                # We'll handle this case below when processing model-group combinations
            
            # Group data by (model_name, token_group)
            grouped_data = defaultdict(list)
            for row in raw_rows:
                model_name = row.get('model_name', '').strip()
                token_group = row.get('token_group', 'default').strip()
                if model_name:  # Only process rows with valid model name
                    grouped_data[(model_name, token_group)].append(row)
            
            # Process each group
            db = SessionLocal()
            try:
                evaluator = StatusEvaluator(db)
                
                # Get all active model-group mappings
                active_mappings = db.query(ModelGroupMap).join(Model).join(ModelGroup).filter(
                    Model.is_active == True,
                    ModelGroup.is_active == True
                ).all()
                
                processed_combinations = set()
                
                # Process combinations that have data
                for (model_name, token_group), rows in grouped_data.items():
                    # Find corresponding model and group in database
                    model = db.query(Model).filter(
                        Model.name == model_name,
                        Model.is_active == True
                    ).first()
                    
                    group = db.query(ModelGroup).filter(
                        ModelGroup.name == token_group,
                        ModelGroup.is_active == True
                    ).first()
                    
                    if not model or not group:
                        logger.warning(f"Model '{model_name}' or group '{token_group}' not found in database")
                        continue
                    
                    # Check if this model-group mapping exists
                    mapping_exists = db.query(ModelGroupMap).filter(
                        ModelGroupMap.model_id == model.id,
                        ModelGroupMap.group_id == group.id
                    ).first()
                    
                    if not mapping_exists:
                        logger.warning(f"No mapping found for model '{model_name}' and group '{token_group}'")
                        continue
                    
                    processed_combinations.add((model.id, group.id))
                    
                    # Calculate metrics
                    metrics = MetricsCalculator.calculate_metrics(rows, model.type)
                    
                    # Evaluate status
                    status_overall = evaluator.evaluate_overall_status(metrics, model.id, group.id)
                    
                    # Create/update snapshot
                    existing_snapshot = db.query(AggSnapshot).filter(
                        AggSnapshot.snapshot_time == window_start,
                        AggSnapshot.model_id == model.id,
                        AggSnapshot.group_id == group.id
                    ).first()
                    
                    if existing_snapshot:
                        # Update existing
                        for key, value in metrics.items():
                            setattr(existing_snapshot, key, value)
                        existing_snapshot.status_overall = status_overall
                        existing_snapshot.no_data_copied = False
                        logger.info(f"Updated existing snapshot for {model_name}/{token_group}")
                    else:
                        # Create new
                        snapshot = AggSnapshot(
                            snapshot_time=window_start,
                            model_id=model.id,
                            group_id=group.id,
                            status_overall=status_overall,
                            no_data_copied=False,
                            **metrics
                        )
                        db.add(snapshot)
                        logger.info(f"Created new snapshot for {model_name}/{token_group}: {metrics['request_count']} requests")
                
                # Handle model-group combinations with no data (copy previous)
                for mapping in active_mappings:
                    if (mapping.model_id, mapping.group_id) not in processed_combinations:
                        # Check if snapshot already exists (maybe from previous run)
                        existing = db.query(AggSnapshot).filter(
                            AggSnapshot.snapshot_time == window_start,
                            AggSnapshot.model_id == mapping.model_id,
                            AggSnapshot.group_id == mapping.group_id
                        ).first()
                        
                        if not existing:
                            self.copy_previous_snapshot(db, mapping.model_id, mapping.group_id, window_start)
                
                db.commit()
                logger.info(f"Successfully processed window {window_start}")
                return True
                
            except Exception as e:
                db.rollback()
                logger.error(f"Error processing window {window_start}: {e}")
                raise
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Failed to process window {window_start}: {e}")
            return False
    
    def run_aggregation(self, target_time: datetime = None) -> bool:
        """Run aggregation for a specific time (or current time)"""
        
        if target_time is None:
            target_time = datetime.utcnow()
        
        # Align to window boundary
        window_start = self.align_to_window(target_time - timedelta(minutes=30))  # Process previous window
        
        logger.info(f"Starting aggregation for window: {window_start}")
        
        # Test remote connection first
        if not self.fetcher.test_connection():
            logger.error("Remote database connection failed")
            return False
        
        # Ensure local database is ready
        Base.metadata.create_all(bind=engine)
        
        return self.process_window(window_start)