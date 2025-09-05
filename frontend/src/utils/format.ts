import { format, formatDistanceToNow } from 'date-fns';

// Format numbers with appropriate units
export const formatNumber = (num: number | undefined | null, precision: number = 2): string => {
  if (num === null || num === undefined) return '—';
  
  if (num >= 1000000) {
    return `${(num / 1000000).toFixed(precision)}M`;
  } else if (num >= 1000) {
    return `${(num / 1000).toFixed(precision)}K`;
  } else {
    return num.toFixed(precision);
  }
};

// Format percentage
export const formatPercent = (num: number | undefined | null, precision: number = 1): string => {
  if (num === null || num === undefined) return '—';
  return `${(num * 100).toFixed(precision)}%`;
};

// Format duration in milliseconds
export const formatDuration = (ms: number | undefined | null): string => {
  if (ms === null || ms === undefined) return '—';
  
  if (ms >= 60000) {
    return `${(ms / 60000).toFixed(1)}m`;
  } else if (ms >= 1000) {
    return `${(ms / 1000).toFixed(1)}s`;
  } else {
    return `${Math.round(ms)}ms`;
  }
};

// Format TPS (tokens per second)
export const formatTPS = (tps: number | undefined | null): string => {
  if (tps === null || tps === undefined) return '—';
  return `${tps.toFixed(1)} tok/s`;
};

// Format timestamp
export const formatTimestamp = (timestamp: string | Date): string => {
  const date = typeof timestamp === 'string' ? new Date(timestamp) : timestamp;
  return format(date, 'yyyy-MM-dd HH:mm:ss');
};

// Format relative time
export const formatRelativeTime = (timestamp: string | Date): string => {
  const date = typeof timestamp === 'string' ? new Date(timestamp) : timestamp;
  return formatDistanceToNow(date, { addSuffix: true });
};

// Get status color class
export const getStatusColor = (status: string): string => {
  switch (status) {
    case 'OK':
      return 'text-status-ok';
    case 'Degraded':
      return 'text-status-degraded';
    case 'Incident':
      return 'text-status-incident';
    default:
      return 'text-status-unknown';
  }
};

// Get status background color class
export const getStatusBgColor = (status: string): string => {
  switch (status) {
    case 'OK':
      return 'bg-status-ok';
    case 'Degraded':
      return 'bg-status-degraded';
    case 'Incident':
      return 'bg-status-incident';
    default:
      return 'bg-status-unknown';
  }
};

// Get status badge classes
export const getStatusBadgeClasses = (status: string): string => {
  const baseClasses = 'inline-flex items-center px-2 py-1 rounded-full text-xs font-medium';
  switch (status) {
    case 'OK':
      return `${baseClasses} bg-green-100 text-green-800`;
    case 'Degraded':
      return `${baseClasses} bg-yellow-100 text-yellow-800`;
    case 'Incident':
      return `${baseClasses} bg-red-100 text-red-800`;
    default:
      return `${baseClasses} bg-gray-100 text-gray-800`;
  }
};