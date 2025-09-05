import numpy as np
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class MetricsCalculator:
    """Calculate aggregated metrics from raw data"""
    
    @staticmethod
    def percentile(values: List[float], p: float) -> Optional[float]:
        """Calculate percentile, handling edge cases"""
        if not values:
            return None
        return float(np.percentile(values, p * 100))
    
    @staticmethod
    def calculate_text_metrics(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate metrics for text models (TPS focus)"""
        
        if not rows:
            return {
                'request_count': 0,
                'success_count': 0,
                'success_rate': None,
                'tps_avg': None,
                'tps_p90': None,
                'use_time_p50_ms': None,
                'use_time_p90_ms': None
            }
        
        request_count = len(rows)
        success_count = sum(1 for row in rows if row.get('is_success', True))
        success_rate = success_count / request_count if request_count > 0 else None
        
        # Calculate TPS (tokens per second) for successful requests
        tps_values = []
        use_time_values = []
        
        for row in rows:
            if not row.get('is_success', True):
                continue
                
            completion_tokens = row.get('completion_tokens', 0)
            use_time_ms = row.get('use_time_ms', 0)
            
            if use_time_ms > 0 and completion_tokens > 0:
                use_time_s = use_time_ms / 1000.0
                tps = completion_tokens / use_time_s
                tps_values.append(tps)
            
            if use_time_ms > 0:
                use_time_values.append(use_time_ms)
        
        # Calculate aggregates
        tps_avg = np.mean(tps_values) if tps_values else None
        tps_p90 = MetricsCalculator.percentile(tps_values, 0.9) if tps_values else None
        use_time_p50_ms = MetricsCalculator.percentile(use_time_values, 0.5) if use_time_values else None
        use_time_p90_ms = MetricsCalculator.percentile(use_time_values, 0.9) if use_time_values else None
        
        logger.debug(f"Text metrics: req={request_count}, succ={success_count}, tps_avg={tps_avg:.2f if tps_avg else None}")
        
        return {
            'request_count': request_count,
            'success_count': success_count,
            'success_rate': success_rate,
            'tps_avg': tps_avg,
            'tps_p90': tps_p90,
            'use_time_p50_ms': use_time_p50_ms,
            'use_time_p90_ms': use_time_p90_ms,
            'duration_p50_ms': None,  # Not applicable for text
            'duration_p90_ms': None   # Not applicable for text
        }
    
    @staticmethod
    def calculate_media_metrics(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate metrics for media models (duration focus)"""
        
        if not rows:
            return {
                'request_count': 0,
                'success_count': 0,
                'success_rate': None,
                'duration_p50_ms': None,
                'duration_p90_ms': None,
                'use_time_p50_ms': None,
                'use_time_p90_ms': None
            }
        
        request_count = len(rows)
        success_count = sum(1 for row in rows if row.get('is_success', True))
        success_rate = success_count / request_count if request_count > 0 else None
        
        # Calculate duration metrics for successful requests
        duration_values = []
        
        for row in rows:
            if not row.get('is_success', True):
                continue
                
            use_time_ms = row.get('use_time_ms', 0)
            if use_time_ms > 0:
                duration_values.append(use_time_ms)
        
        # Calculate aggregates
        duration_p50_ms = MetricsCalculator.percentile(duration_values, 0.5) if duration_values else None
        duration_p90_ms = MetricsCalculator.percentile(duration_values, 0.9) if duration_values else None
        use_time_p50_ms = duration_p50_ms  # Same for media models
        use_time_p90_ms = duration_p90_ms  # Same for media models
        
        logger.debug(f"Media metrics: req={request_count}, succ={success_count}, dur_p90={duration_p90_ms:.2f if duration_p90_ms else None}ms")
        
        return {
            'request_count': request_count,
            'success_count': success_count,
            'success_rate': success_rate,
            'tps_avg': None,  # Not applicable for media
            'tps_p90': None,  # Not applicable for media
            'duration_p50_ms': duration_p50_ms,
            'duration_p90_ms': duration_p90_ms,
            'use_time_p50_ms': use_time_p50_ms,
            'use_time_p90_ms': use_time_p90_ms
        }
    
    @staticmethod
    def calculate_metrics(rows: List[Dict[str, Any]], model_type: str) -> Dict[str, Any]:
        """Calculate metrics based on model type"""
        
        if model_type == 'text':
            return MetricsCalculator.calculate_text_metrics(rows)
        elif model_type == 'media':
            return MetricsCalculator.calculate_media_metrics(rows)
        else:
            logger.warning(f"Unknown model type: {model_type}, defaulting to text metrics")
            return MetricsCalculator.calculate_text_metrics(rows)