import React from 'react';
import { GroupLatest, ModelInfo } from '../types/api';
import { StatusBadge } from './StatusBadge';
import { formatPercent, formatTPS, formatDuration, formatRelativeTime, formatNumber } from '../utils/format';

interface GroupCardProps {
  group: GroupLatest;
  model: ModelInfo;
  onViewDetails: () => void;
}

export const GroupCard: React.FC<GroupCardProps> = ({ group, model, onViewDetails }) => {
  const { latest } = group;
  
  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">
            {group.group_name}
          </h3>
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

      {latest ? (
        <div className="space-y-4">
          {/* Key Metrics */}
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-gray-50 rounded-lg p-3">
              <p className="text-xs text-gray-500 mb-1">Success Rate</p>
              <p className="text-xl font-bold text-gray-900">
                {formatPercent(latest.metrics.success_rate)}
              </p>
            </div>
            
            {model.type === 'text' ? (
              <div className="bg-gray-50 rounded-lg p-3">
                <p className="text-xs text-gray-500 mb-1">TPS (Average)</p>
                <p className="text-xl font-bold text-gray-900">
                  {formatTPS(latest.metrics.tps_avg)}
                </p>
              </div>
            ) : (
              <div className="bg-gray-50 rounded-lg p-3">
                <p className="text-xs text-gray-500 mb-1">Duration (P90)</p>
                <p className="text-xl font-bold text-gray-900">
                  {formatDuration(latest.metrics.duration_p90_ms)}
                </p>
              </div>
            )}
          </div>

          {/* Additional Metrics */}
          <div className="space-y-2">
            <div className="flex justify-between">
              <span className="text-sm text-gray-500">Requests</span>
              <span className="text-sm font-medium">
                {formatNumber(latest.request_count, 0)}
              </span>
            </div>
            
            {model.type === 'text' && (
              <>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-500">TPS (P90)</span>
                  <span className="text-sm font-medium">
                    {formatTPS(latest.metrics.tps_p90)}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-500">Response Time (P90)</span>
                  <span className="text-sm font-medium">
                    {formatDuration(latest.metrics.use_time_p90_ms)}
                  </span>
                </div>
              </>
            )}
            
            {model.type === 'media' && (
              <div className="flex justify-between">
                <span className="text-sm text-gray-500">Duration (P50)</span>
                <span className="text-sm font-medium">
                  {formatDuration(latest.metrics.duration_p50_ms)}
                </span>
              </div>
            )}
          </div>
          
          {/* Footer */}
          <div className="pt-3 border-t border-gray-100 flex items-center justify-between">
            <p className="text-xs text-gray-500">
              {formatRelativeTime(latest.snapshot_time)}
            </p>
            <button 
              onClick={onViewDetails}
              className="text-sm text-blue-600 hover:text-blue-800 font-medium"
            >
              View Details →
            </button>
          </div>
        </div>
      ) : (
        <div className="text-center py-8">
          <p className="text-gray-500">No data available</p>
          <button 
            onClick={onViewDetails}
            className="mt-2 text-sm text-blue-600 hover:text-blue-800 font-medium"
          >
            View Details →
          </button>
        </div>
      )}
    </div>
  );
};