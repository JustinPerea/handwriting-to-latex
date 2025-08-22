import React, { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { checkHealth } from '../../services/api';
import { HealthCheckResponse } from '../../types/api';

/**
 * HealthCheck Component
 * 
 * Displays backend system health status for debugging and integration testing
 */
const HealthCheck: React.FC = () => {
  const [showDetails, setShowDetails] = useState(false);

  const { data, isLoading, isError, error, refetch } = useQuery<HealthCheckResponse>({
    queryKey: ['health'],
    queryFn: checkHealth,
    refetchInterval: 30000, // Check every 30 seconds
    retry: 2,
  });

  if (isLoading) {
    return (
      <div className="bg-gray-100 rounded-lg p-4">
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 border-2 border-gray-400 border-t-transparent rounded-full animate-spin" />
          <span className="text-sm text-gray-600">Checking system health...</span>
        </div>
      </div>
    );
  }

  if (isError || !data) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 bg-red-500 rounded-full" />
            <span className="text-sm font-medium text-red-800">
              Backend Unavailable
            </span>
          </div>
          <button
            onClick={() => refetch()}
            className="text-sm text-red-600 hover:text-red-800 underline"
          >
            Retry
          </button>
        </div>
        <p className="text-sm text-red-700 mt-1">
          {error instanceof Error ? error.message : 'Unable to connect to backend'}
        </p>
      </div>
    );
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'healthy':
        return 'bg-green-500';
      case 'degraded':
        return 'bg-yellow-500';
      case 'unhealthy':
        return 'bg-red-500';
      default:
        return 'bg-gray-500';
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'healthy':
        return 'All Systems Operational';
      case 'degraded':
        return 'Some Issues Detected';
      case 'unhealthy':
        return 'System Issues';
      default:
        return 'Unknown Status';
    }
  };

  return (
    <div className="bg-white border border-gray-200 rounded-lg p-4">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <div className={`w-3 h-3 rounded-full ${getStatusColor(data.status)}`} />
          <span className="text-sm font-medium text-gray-900">
            Backend Status: {getStatusText(data.status)}
          </span>
        </div>
        <button
          onClick={() => setShowDetails(!showDetails)}
          className="text-sm text-gray-600 hover:text-gray-900"
        >
          {showDetails ? 'Hide' : 'Show'} Details
        </button>
      </div>

      {showDetails && (
        <div className="space-y-3 mt-4 pt-4 border-t border-gray-200">
          {/* Component status */}
          <div className="space-y-2">
            <h4 className="text-sm font-medium text-gray-700">Components:</h4>
            {Object.entries(data.components).map(([component, info]) => (
              <div key={component} className="flex items-center justify-between text-sm">
                <div className="flex items-center gap-2">
                  <div className={`w-2 h-2 rounded-full ${getStatusColor(info.status)}`} />
                  <span className="capitalize">{component.replace('_', ' ')}</span>
                </div>
                <span className="text-gray-600">
                  {info.response_time_ms}ms
                </span>
              </div>
            ))}
          </div>

          {/* System info */}
          <div className="text-sm text-gray-600 space-y-1">
            <div className="flex justify-between">
              <span>Version:</span>
              <span>{data.version}</span>
            </div>
            <div className="flex justify-between">
              <span>Uptime:</span>
              <span>{Math.round(data.uptime_seconds / 60)} minutes</span>
            </div>
            <div className="flex justify-between">
              <span>Last Check:</span>
              <span>{new Date(data.timestamp).toLocaleTimeString()}</span>
            </div>
          </div>

          {/* Refresh button */}
          <button
            onClick={() => refetch()}
            className="w-full mt-3 px-3 py-2 text-sm bg-gray-100 hover:bg-gray-200 rounded transition-colors"
          >
            Refresh Status
          </button>
        </div>
      )}
    </div>
  );
};

export default HealthCheck;