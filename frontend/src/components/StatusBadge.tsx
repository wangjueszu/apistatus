import React from 'react';
import { getStatusBadgeClasses } from '../utils/format';

interface StatusBadgeProps {
  status: string;
  size?: 'sm' | 'md' | 'lg';
  noDataCopied?: boolean;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ 
  status, 
  size = 'md', 
  noDataCopied = false 
}) => {
  const sizeClasses = {
    sm: 'px-1.5 py-0.5 text-xs',
    md: 'px-2 py-1 text-xs',
    lg: 'px-3 py-1.5 text-sm'
  };

  const classes = getStatusBadgeClasses(status);
  const sizeClass = sizeClasses[size];
  
  return (
    <span 
      className={`${classes} ${sizeClass} ${noDataCopied ? 'opacity-60 italic' : ''}`}
      title={noDataCopied ? 'No new data - copied from previous window' : undefined}
    >
      {status}
      {noDataCopied && ' (copied)'}
    </span>
  );
};