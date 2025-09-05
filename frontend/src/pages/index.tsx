import React, { useState, useEffect } from 'react';
import Head from 'next/head';
import { useRouter } from 'next/router';
import { ModelSummary, ModelListResponse } from '../types/api';
import { ModelCard } from '../components/ModelCard';
import { api, handleApiError } from '../utils/api';
import { RefreshCw, Settings } from 'lucide-react';

export default function HomePage() {
  const [models, setModels] = useState<ModelSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const router = useRouter();

  const fetchModels = async () => {
    try {
      setError(null);
      const response = await api.get<ModelListResponse>('/api/public/models');
      setModels(response.data.models);
      setLastUpdated(new Date());
    } catch (err) {
      setError(handleApiError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchModels();
    
    // Auto-refresh every 2 minutes
    const interval = setInterval(fetchModels, 2 * 60 * 1000);
    
    return () => clearInterval(interval);
  }, []);

  const handleModelClick = (model: ModelSummary) => {
    router.push(`/model/${model.id}`);
  };

  const handleRefresh = () => {
    setLoading(true);
    fetchModels();
  };

  const handleAdminClick = () => {
    router.push('/admin');
  };

  if (loading && !models.length) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <RefreshCw className="w-8 h-8 animate-spin mx-auto mb-4 text-blue-600" />
          <p className="text-gray-600">Loading models...</p>
        </div>
      </div>
    );
  }

  return (
    <>
      <Head>
        <title>API Status Dashboard</title>
        <meta name="description" content="Monitor API model performance and availability" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <link rel="icon" href="/favicon.ico" />
      </Head>

      <div className="min-h-screen bg-gray-50">
        {/* Header */}
        <header className="bg-white shadow-sm border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between items-center py-6">
              <div>
                <h1 className="text-3xl font-bold text-gray-900">API Status Dashboard</h1>
                <p className="mt-1 text-sm text-gray-500">
                  Monitor model performance and availability
                </p>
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
                
                <button
                  onClick={handleAdminClick}
                  className="inline-flex items-center px-3 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700"
                >
                  <Settings className="w-4 h-4 mr-2" />
                  Admin
                </button>
              </div>
            </div>
          </div>
        </header>

        {/* Main Content */}
        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {error && (
            <div className="mb-6 bg-red-50 border border-red-200 rounded-md p-4">
              <div className="flex">
                <div className="ml-3">
                  <h3 className="text-sm font-medium text-red-800">Error</h3>
                  <p className="mt-1 text-sm text-red-700">{error}</p>
                </div>
              </div>
            </div>
          )}

          {models.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-xl text-gray-500 mb-4">No models found</p>
              <p className="text-gray-400">
                Models will appear here once they are configured and have data.
              </p>
            </div>
          ) : (
            <>
              <div className="mb-6">
                <h2 className="text-xl font-semibold text-gray-900">Model Overview</h2>
                <p className="text-sm text-gray-500">
                  Click on any model to view detailed group performance
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
                {models.map((model) => (
                  <ModelCard
                    key={model.id}
                    model={model}
                    onClick={() => handleModelClick(model)}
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