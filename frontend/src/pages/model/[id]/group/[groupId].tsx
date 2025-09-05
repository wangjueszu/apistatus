import React, { useState, useEffect } from 'react';
import Head from 'next/head';
import { useRouter } from 'next/router';
import { TimeSeriesResponse, ModelDetailResponse, TimeSeriesPoint } from '../../../../types/api';
import { TimeSeriesChart } from '../../../../components/TimeSeriesChart';
import { StatusBadge } from '../../../../components/StatusBadge';
import { api, handleApiError } from '../../../../utils/api';
import { formatTimestamp, formatPercent, formatTPS, formatDuration, formatNumber } from '../../../../utils/format';
import { ArrowLeft, RefreshCw, Download, Calendar } from 'lucide-react';

type TimeRange = '24h' | '7d' | '30d' | 'custom';

export default function GroupDetailPage() {
  const [modelData, setModelData] = useState<ModelDetailResponse | null>(null);
  const [timeSeriesData, setTimeSeriesData] = useState<TimeSeriesPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [chartLoading, setChartLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [timeRange, setTimeRange] = useState<TimeRange>('24h');
  const [customFrom, setCustomFrom] = useState('');
  const [customTo, setCustomTo] = useState('');
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  
  const router = useRouter();
  const { id, groupId } = router.query;

  const getTimeRangeParams = (range: TimeRange) => {
    const now = new Date();
    let from: string;
    
    switch (range) {
      case '24h':
        from = new Date(now.getTime() - 24 * 60 * 60 * 1000).toISOString();
        break;
      case '7d':
        from = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000).toISOString();
        break;
      case '30d':
        from = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000).toISOString();
        break;
      case 'custom':
        from = customFrom ? new Date(customFrom).toISOString() : new Date(now.getTime() - 24 * 60 * 60 * 1000).toISOString();
        break;
      default:
        from = new Date(now.getTime() - 24 * 60 * 60 * 1000).toISOString();
    }
    
    const to = range === 'custom' && customTo ? new Date(customTo).toISOString() : now.toISOString();
    
    return { from, to };
  };

  const fetchModelDetail = async () => {
    if (!id) return;

    try {
      const response = await api.get<ModelDetailResponse>(`/api/public/models/${id}/latest`);
      setModelData(response.data);
    } catch (err) {
      setError(handleApiError(err));
    }
  };

  const fetchTimeSeries = async (range: TimeRange = timeRange) => {
    if (!id || !groupId) return;

    try {
      setChartLoading(true);
      setError(null);
      
      const { from, to } = getTimeRangeParams(range);
      
      const response = await api.get<TimeSeriesResponse>(
        `/api/public/models/${id}/groups/${groupId}/series`,
        {
          params: { from, to, interval: '30m' }
        }
      );
      
      setTimeSeriesData(response.data.points);
      setLastUpdated(new Date());
    } catch (err) {
      setError(handleApiError(err));
    } finally {
      setChartLoading(false);
    }
  };

  useEffect(() => {
    if (id && groupId) {
      Promise.all([
        fetchModelDetail(),
        fetchTimeSeries()
      ]).finally(() => setLoading(false));
    }
  }, [id, groupId]);

  const handleTimeRangeChange = (range: TimeRange) => {
    setTimeRange(range);
    fetchTimeSeries(range);
  };

  const handleCustomRangeApply = () => {
    if (customFrom && customTo) {
      fetchTimeSeries('custom');
    }
  };

  const handleRefresh = () => {
    setChartLoading(true);
    Promise.all([
      fetchModelDetail(),
      fetchTimeSeries()
    ]);
  };

  const handleBack = () => {
    router.push(`/model/${id}`);
  };

  const handleExportCSV = () => {
    if (!id || !groupId) return;
    
    const { from, to } = getTimeRangeParams(timeRange);
    const exportUrl = `${api.defaults.baseURL}/api/public/export.csv?model_id=${id}&group_id=${groupId}&from=${from}&to=${to}`;
    
    window.open(exportUrl, '_blank');
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <RefreshCw className="w-8 h-8 animate-spin mx-auto mb-4 text-blue-600" />
          <p className="text-gray-600">Loading details...</p>
        </div>
      </div>
    );
  }

  if (error && !modelData) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <h2 className="text-xl font-semibold text-gray-900 mb-2">Error</h2>
          <p className="text-gray-600 mb-4">{error}</p>
          <button
            onClick={handleBack}
            className="text-blue-600 hover:text-blue-800 font-medium"
          >
            ← Go Back
          </button>
        </div>
      </div>
    );
  }

  const currentGroup = modelData?.groups.find(g => g.group_id.toString() === groupId);

  return (
    <>
      <Head>
        <title>
          {currentGroup?.group_name} - {modelData?.model.display_name || modelData?.model.name} - API Status Dashboard
        </title>
      </Head>

      <div className="min-h-screen bg-gray-50">
        {/* Header */}
        <header className="bg-white shadow-sm border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between items-center py-6">
              <div className="flex items-center space-x-4">
                <button
                  onClick={handleBack}
                  className="inline-flex items-center text-sm font-medium text-gray-500 hover:text-gray-700"
                >
                  <ArrowLeft className="w-4 h-4 mr-1" />
                  Back to Model
                </button>
                
                <div>
                  <h1 className="text-2xl font-bold text-gray-900">
                    {currentGroup?.group_name} - {modelData?.model.display_name || modelData?.model.name}
                  </h1>
                  <div className="mt-1 flex items-center space-x-4">
                    <p className="text-sm text-gray-500 capitalize">
                      {modelData?.model.type} model detailed metrics
                    </p>
                    {currentGroup?.latest && (
                      <StatusBadge 
                        status={currentGroup.latest.status_overall}
                        noDataCopied={currentGroup.latest.no_data_copied}
                      />
                    )}
                  </div>
                </div>
              </div>
              
              <div className="flex items-center space-x-4">
                {lastUpdated && (
                  <p className="text-xs text-gray-500">
                    Last updated: {lastUpdated.toLocaleTimeString()}
                  </p>
                )}
                
                <button
                  onClick={handleExportCSV}
                  className="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
                >
                  <Download className="w-4 h-4 mr-2" />
                  Export CSV
                </button>
                
                <button
                  onClick={handleRefresh}
                  disabled={chartLoading}
                  className="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
                >
                  <RefreshCw className={`w-4 h-4 mr-2 ${chartLoading ? 'animate-spin' : ''}`} />
                  Refresh
                </button>
              </div>
            </div>
          </div>
        </header>

        {/* Main Content */}
        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {error && (
            <div className="mb-6 bg-red-50 border border-red-200 rounded-md p-4">
              <p className="text-sm text-red-700">{error}</p>
            </div>
          )}

          {/* Current Status Summary */}
          {currentGroup?.latest && (
            <div className="mb-8 bg-white rounded-lg shadow-sm border border-gray-200 p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Current Status</h2>
              
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="bg-gray-50 rounded-lg p-4">
                  <p className="text-sm text-gray-500 mb-1">Requests</p>
                  <p className="text-2xl font-bold text-gray-900">
                    {formatNumber(currentGroup.latest.request_count, 0)}
                  </p>
                </div>
                
                <div className="bg-gray-50 rounded-lg p-4">
                  <p className="text-sm text-gray-500 mb-1">Success Rate</p>
                  <p className="text-2xl font-bold text-gray-900">
                    {formatPercent(currentGroup.latest.metrics.success_rate)}
                  </p>
                </div>
                
                {modelData?.model.type === 'text' ? (
                  <>
                    <div className="bg-gray-50 rounded-lg p-4">
                      <p className="text-sm text-gray-500 mb-1">TPS (Avg)</p>
                      <p className="text-2xl font-bold text-gray-900">
                        {formatTPS(currentGroup.latest.metrics.tps_avg)}
                      </p>
                    </div>
                    <div className="bg-gray-50 rounded-lg p-4">
                      <p className="text-sm text-gray-500 mb-1">TPS (P90)</p>
                      <p className="text-2xl font-bold text-gray-900">
                        {formatTPS(currentGroup.latest.metrics.tps_p90)}
                      </p>
                    </div>
                  </>
                ) : (
                  <>
                    <div className="bg-gray-50 rounded-lg p-4">
                      <p className="text-sm text-gray-500 mb-1">Duration (P50)</p>
                      <p className="text-2xl font-bold text-gray-900">
                        {formatDuration(currentGroup.latest.metrics.duration_p50_ms)}
                      </p>
                    </div>
                    <div className="bg-gray-50 rounded-lg p-4">
                      <p className="text-sm text-gray-500 mb-1">Duration (P90)</p>
                      <p className="text-2xl font-bold text-gray-900">
                        {formatDuration(currentGroup.latest.metrics.duration_p90_ms)}
                      </p>
                    </div>
                  </>
                )}
              </div>
              
              <p className="mt-4 text-sm text-gray-500">
                Last snapshot: {formatTimestamp(currentGroup.latest.snapshot_time)}
              </p>
            </div>
          )}

          {/* Time Range Controls */}
          <div className="mb-6 bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Time Range</h3>
            
            <div className="flex flex-wrap items-center gap-4">
              {(['24h', '7d', '30d', 'custom'] as TimeRange[]).map((range) => (
                <button
                  key={range}
                  onClick={() => handleTimeRangeChange(range)}
                  className={`px-4 py-2 rounded-md text-sm font-medium ${
                    timeRange === range
                      ? 'bg-blue-100 text-blue-800 border border-blue-200'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  {range === '24h' ? 'Last 24 Hours' :
                   range === '7d' ? 'Last 7 Days' :
                   range === '30d' ? 'Last 30 Days' :
                   'Custom Range'}
                </button>
              ))}
            </div>

            {timeRange === 'custom' && (
              <div className="mt-4 flex items-center gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">From</label>
                  <input
                    type="datetime-local"
                    value={customFrom}
                    onChange={(e) => setCustomFrom(e.target.value)}
                    className="border border-gray-300 rounded-md px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">To</label>
                  <input
                    type="datetime-local"
                    value={customTo}
                    onChange={(e) => setCustomTo(e.target.value)}
                    className="border border-gray-300 rounded-md px-3 py-2 text-sm"
                  />
                </div>
                <button
                  onClick={handleCustomRangeApply}
                  className="mt-6 inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700"
                >
                  <Calendar className="w-4 h-4 mr-2" />
                  Apply
                </button>
              </div>
            )}
          </div>

          {/* Time Series Chart */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Performance Over Time</h3>
            
            {chartLoading ? (
              <div className="flex items-center justify-center h-96">
                <RefreshCw className="w-8 h-8 animate-spin text-blue-600" />
              </div>
            ) : modelData ? (
              <TimeSeriesChart
                data={timeSeriesData}
                model={modelData.model}
                height={400}
              />
            ) : null}
          </div>
        </main>
      </div>
    </>
  );
}