import React from 'react';
import { ModelSummary } from '../types/api';
import { StatusBadge } from './StatusBadge';
import { formatPercent, formatTPS, formatDuration, formatRelativeTime } from '../utils/format';

interface ModelCardProps {
  model: ModelSummary;
  onClick: () => void;
}

export const ModelCard: React.FC<ModelCardProps> = ({ model, onClick }) => {
  const { latest } = model;
  
  return (
    <div 
      className="bg-white rounded-lg shadow-sm border border-gray-200 p-4 cursor-pointer hover:shadow-md transition-shadow"
      onClick={onClick}
    >
      <div className="flex items-center justify-between mb-3">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">
            {model.display_name || model.name}
          </h3>
          <p className="text-sm text-gray-500 capitalize">{model.type} model</p>
        </div>
        
        {latest ? (
          <StatusBadge 
            status={latest.status_overall} 
            size="lg"
            noDataCopied={latest.no_data_copied}
          />
        ) : (
          <StatusBadge status="Unknown" size="lg" />
        )}
      </div>

      {latest && (
        <div className="space-y-2">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-xs text-gray-500">Success Rate</p>
              <p className="text-sm font-medium">
                {formatPercent(latest.metrics.success_rate)}
              </p>
            </div>
            
            {model.type === 'text' ? (
              <div>
                <p className="text-xs text-gray-500">TPS (Avg)</p>
                <p className="text-sm font-medium">
                  {formatTPS(latest.metrics.tps_avg)}
                </p>
              </div>
            ) : (
              <div>
                <p className="text-xs text-gray-500">Duration (P90)</p>
                <p className="text-sm font-medium">
                  {formatDuration(latest.metrics.duration_p90_ms)}
                </p>
              </div>
            )}
          </div>
          
          <div className="pt-2 border-t border-gray-100">
            <p className="text-xs text-gray-500">
              Last updated {formatRelativeTime(latest.snapshot_time)}
            </p>
          </div>
        </div>
      )}
    </div>
  );
};