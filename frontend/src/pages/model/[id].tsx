import React, { useState, useEffect } from 'react';
import Head from 'next/head';
import { useRouter } from 'next/router';
import { ModelDetailResponse, GroupLatest, ModelInfo } from '../../types/api';
import { GroupCard } from '../../components/GroupCard';
import { api, handleApiError } from '../../utils/api';
import { ArrowLeft, RefreshCw } from 'lucide-react';

export default function ModelDetailPage() {
  const [modelData, setModelData] = useState<ModelDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const router = useRouter();
  const { id } = router.query;

  const fetchModelDetail = async () => {
    if (!id) return;

    try {
      setError(null);
      const response = await api.get<ModelDetailResponse>(`/api/public/models/${id}/latest`);
      setModelData(response.data);
      setLastUpdated(new Date());
    } catch (err) {
      setError(handleApiError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (id) {
      fetchModelDetail();
      
      // Auto-refresh every 2 minutes
      const interval = setInterval(fetchModelDetail, 2 * 60 * 1000);
      
      return () => clearInterval(interval);
    }
  }, [id]);

  const handleBack = () => {
    router.back();
  };

  const handleRefresh = () => {
    setLoading(true);
    fetchModelDetail();
  };

  const handleViewDetails = (group: GroupLatest, model: ModelInfo) => {
    router.push(`/model/${model.id}/group/${group.group_id}`);
  };

  if (loading && !modelData) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <RefreshCw className="w-8 h-8 animate-spin mx-auto mb-4 text-blue-600" />
          <p className="text-gray-600">Loading model details...</p>
        </div>
      </div>
    );
  }

  if (error) {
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

  if (!modelData) {
    return null;
  }

  return (
    <>
      <Head>
        <title>{modelData.model.display_name || modelData.model.name} - API Status Dashboard</title>
        <meta name="description" content={`Performance details for ${modelData.model.display_name || modelData.model.name}`} />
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
                  Back
                </button>
                
                <div>
                  <h1 className="text-2xl font-bold text-gray-900">
                    {modelData.model.display_name || modelData.model.name}
                  </h1>
                  <p className="mt-1 text-sm text-gray-500 capitalize">
                    {modelData.model.type} model performance by group
                  </p>
                </div>
              </div>
              
              <div className="flex items-center space-x-4">
                {lastUpdated && (
                  <p className="text-xs text-gray-500">
                    Last updated: {lastUpdated.toLocaleTimeString()}
                  </p>
                )}
                
                <button
                  onClick={handleRefresh}
                  disabled={loading}
                  className="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
                >
                  <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
                  Refresh
                </button>
              </div>
            </div>
          </div>
        </header>

        {/* Main Content */}
        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {modelData.groups.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-xl text-gray-500 mb-4">No groups found</p>
              <p className="text-gray-400">
                Groups will appear here once they are configured for this model.
              </p>
            </div>
          ) : (
            <>
              <div className="mb-6">
                <h2 className="text-xl font-semibold text-gray-900">
                  Performance by Group
                </h2>
                <p className="text-sm text-gray-500">
                  Current status and metrics for each group
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {modelData.groups.map((group) => (
                  <GroupCard
                    key={group.group_id}
                    group={group}
                    model={modelData.model}
                    onViewDetails={() => handleViewDetails(group, modelData.model)}
                  />
                ))}
              </div>
            </>
          )}
        </main>
      </div>
    </>
  );
}