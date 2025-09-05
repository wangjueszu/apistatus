import React, { useEffect } from 'react';
import { useRouter } from 'next/router';
import { getAuthToken } from '../../utils/api';
import Head from 'next/head';
import { Settings, Database, BarChart3, Users } from 'lucide-react';

export default function AdminDashboard() {
  const router = useRouter();

  useEffect(() => {
    // Check if user is authenticated
    const token = getAuthToken();
    if (!token) {
      router.push('/admin/login');
    }
  }, [router]);

  const adminSections = [
    {
      title: 'Models & Groups',
      description: 'Manage models, groups, and their relationships',
      icon: BarChart3,
      href: '/admin/models',
      color: 'bg-blue-500'
    },
    {
      title: 'Thresholds',
      description: 'Configure alert thresholds for different metrics',
      icon: Settings,
      href: '/admin/thresholds',
      color: 'bg-green-500'
    },
    {
      title: 'Data Sources',
      description: 'Configure remote database connections',
      icon: Database,
      href: '/admin/datasources',
      color: 'bg-purple-500'
    },
    {
      title: 'Users',
      description: 'Manage admin users and permissions',
      icon: Users,
      href: '/admin/users',
      color: 'bg-orange-500'
    }
  ];

  return (
    <>
      <Head>
        <title>Admin Dashboard - API Status Dashboard</title>
      </Head>

      <div className="min-h-screen bg-gray-50">
        {/* Header */}
        <header className="bg-white shadow-sm border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between items-center py-6">
              <div>
                <h1 className="text-2xl font-bold text-gray-900">Admin Dashboard</h1>
                <p className="mt-1 text-sm text-gray-500">
                  Manage system configuration and settings
                </p>
              </div>
              
              <div className="flex items-center space-x-4">
                <button
                  onClick={() => router.push('/')}
                  className="text-sm text-gray-600 hover:text-gray-800"
                >
                  ← Back to Dashboard
                </button>
                <button
                  onClick={() => {
                    // Clear token and redirect to login
                    localStorage.removeItem('admin_token');
                    router.push('/admin/login');
                  }}
                  className="px-4 py-2 text-sm font-medium text-white bg-red-600 hover:bg-red-700 rounded-md"
                >
                  Logout
                </button>
              </div>
            </div>
          </div>
        </header>

        {/* Main Content */}
        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {adminSections.map((section) => {
              const Icon = section.icon;
              return (
                <div
                  key={section.href}
                  onClick={() => router.push(section.href)}
                  className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 cursor-pointer hover:shadow-md transition-shadow"
                >
                  <div className="flex items-center mb-4">
                    <div className={`p-3 rounded-lg ${section.color} mr-4`}>
                      <Icon className="w-6 h-6 text-white" />
                    </div>
                    <h3 className="text-lg font-semibold text-gray-900">
                      {section.title}
                    </h3>
                  </div>
                  <p className="text-gray-600 mb-4">{section.description}</p>
                  <div className="text-sm text-blue-600 font-medium">
                    Configure →
                  </div>
                </div>
              );
            })}
          </div>

          {/* Quick Stats */}
          <div className="mt-8 bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">System Status</h2>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="text-center">
                <p className="text-2xl font-bold text-blue-600">—</p>
                <p className="text-sm text-gray-500">Active Models</p>
              </div>
              <div className="text-center">
                <p className="text-2xl font-bold text-green-600">—</p>
                <p className="text-sm text-gray-500">Active Groups</p>
              </div>
              <div className="text-center">
                <p className="text-2xl font-bold text-purple-600">—</p>
                <p className="text-sm text-gray-500">Data Sources</p>
              </div>
              <div className="text-center">
                <p className="text-2xl font-bold text-orange-600">—</p>
                <p className="text-sm text-gray-500">Last Aggregation</p>
              </div>
            </div>
            <p className="mt-4 text-sm text-gray-500 text-center">
              System statistics will be displayed here once the API is connected
            </p>
          </div>
        </main>
      </div>
    </>
  );
}