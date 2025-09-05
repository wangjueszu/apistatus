from typing import Dict, Optional, Tuple
from sqlalchemy.orm import Session
from ..models.models import Threshold

class StatusEvaluator:
    """Evaluates metrics and determines status based on thresholds"""
    
    # Default thresholds
    DEFAULT_THRESHOLDS = {
        'success_rate': {
            'warn': 0.98,
            'incident': 0.90,
            'compare_op': '>='
        },
        'tps_avg': {
            'warn': 40,
            'incident': 20,
            'compare_op': '>='
        },
        'tps_p90': {
            'warn': 30,
            'incident': 15,
            'compare_op': '>='
        },
        'duration_p90_ms': {
            'warn': 15000,
            'incident': 30000,
            'compare_op': '<='
        },
        'duration_p50_ms': {
            'warn': 10000,
            'incident': 20000,
            'compare_op': '<='
        }
    }
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_threshold(self, model_id: Optional[int], group_id: Optional[int], metric: str) -> Dict:
        """Get threshold for specific model+group+metric, fallback to defaults"""
        
        # Try to get specific threshold
        threshold = self.db.query(Threshold).filter(
            Threshold.model_id == model_id,
            Threshold.group_id == group_id,
            Threshold.metric == metric
        ).first()
        
        if threshold:
            return {
                'warn': threshold.warn,
                'incident': threshold.incident,
                'compare_op': threshold.compare_op
            }
        
        # Try model-only threshold
        if model_id:
            threshold = self.db.query(Threshold).filter(
                Threshold.model_id == model_id,
                Threshold.group_id.is_(None),
                Threshold.metric == metric
            ).first()
            
            if threshold:
                return {
                    'warn': threshold.warn,
                    'incident': threshold.incident,
                    'compare_op': threshold.compare_op
                }
        
        # Try group-only threshold
        if group_id:
            threshold = self.db.query(Threshold).filter(
                Threshold.model_id.is_(None),
                Threshold.group_id == group_id,
                Threshold.metric == metric
            ).first()
            
            if threshold:
                return {
                    'warn': threshold.warn,
                    'incident': threshold.incident,
                    'compare_op': threshold.compare_op
                }
        
        # Try global threshold
        threshold = self.db.query(Threshold).filter(
            Threshold.model_id.is_(None),
            Threshold.group_id.is_(None),
            Threshold.metric == metric
        ).first()
        
        if threshold:
            return {
                'warn': threshold.warn,
                'incident': threshold.incident,
                'compare_op': threshold.compare_op
            }
        
        # Fall back to defaults
        return self.DEFAULT_THRESHOLDS.get(metric, {
            'warn': None,
            'incident': None,
            'compare_op': '<='
        })
    
    def evaluate_metric(self, value: Optional[float], threshold: Dict) -> str:
        """Evaluate single metric against threshold"""
        if value is None:
            return 'Unknown'
        
        warn_val = threshold.get('warn')
        incident_val = threshold.get('incident')
        compare_op = threshold.get('compare_op', '<=')
        
        if warn_val is None or incident_val is None:
            return 'OK'  # No threshold configured
        
        if compare_op == '>=':
            # Higher is better (e.g., success_rate, tps)
            if value < incident_val:
                return 'Incident'
            elif value < warn_val:
                return 'Degraded'
            else:
                return 'OK'
        else:  # '<='
            # Lower is better (e.g., duration_ms)
            if value > incident_val:
                return 'Incident'
            elif value > warn_val:
                return 'Degraded'
            else:
                return 'OK'
    
    def evaluate_overall_status(self, metrics: Dict, model_id: Optional[int], group_id: Optional[int]) -> str:
        """Evaluate overall status from all metrics"""
        
        # List of metrics to evaluate
        metric_names = ['success_rate', 'tps_avg', 'tps_p90', 'duration_p50_ms', 'duration_p90_ms']
        
        statuses = []
        
        for metric_name in metric_names:
            value = metrics.get(metric_name)
            if value is not None:  # Only evaluate metrics that have values
                threshold = self.get_threshold(model_id, group_id, metric_name)
                status = self.evaluate_metric(value, threshold)
                statuses.append(status)
        
        if not statuses:
            return 'Degraded'  # No data
        
        # Overall status logic: any Incident -> Incident, any Degraded -> Degraded, else OK
        if 'Incident' in statuses:
            return 'Incident'
        elif 'Degraded' in statuses:
            return 'Degraded'
        else:
            return 'OK'