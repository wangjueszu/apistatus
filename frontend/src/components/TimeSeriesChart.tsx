import React, { useEffect, useRef } from 'react';
import * as echarts from 'echarts';
import { TimeSeriesPoint, ModelInfo } from '../types/api';
import { formatTimestamp } from '../utils/format';

interface TimeSeriesChartProps {
  data: TimeSeriesPoint[];
  model: ModelInfo;
  height?: number;
}

export const TimeSeriesChart: React.FC<TimeSeriesChartProps> = ({ 
  data, 
  model, 
  height = 400 
}) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current || !data.length) return;

    // Initialize chart
    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current);
    }

    const chart = chartInstance.current;

    // Prepare data
    const timestamps = data.map(point => new Date(point.t).getTime());
    const successRates = data.map(point => point.metrics.success_rate ? point.metrics.success_rate * 100 : null);
    const requestCounts = data.map(point => point.request_count);

    let primaryMetricData: (number | null)[] = [];
    let primaryMetricName = '';
    let primaryMetricUnit = '';

    if (model.type === 'text') {
      primaryMetricData = data.map(point => point.metrics.tps_avg || null);
      primaryMetricName = 'TPS (Average)';
      primaryMetricUnit = 'tok/s';
    } else {
      primaryMetricData = data.map(point => point.metrics.duration_p90_ms || null);
      primaryMetricName = 'Duration (P90)';
      primaryMetricUnit = 'ms';
    }

    const option: echarts.EChartsOption = {
      title: {
        text: `${model.display_name || model.name} - Time Series`,
        left: 'center'
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: {
          type: 'cross'
        },
        formatter: function(params: any) {
          if (!params || !params.length) return '';
          
          const timestamp = new Date(params[0].axisValue);
          const dataIndex = params[0].dataIndex;
          const point = data[dataIndex];
          
          let tooltip = `<strong>${formatTimestamp(timestamp)}</strong><br/>`;
          tooltip += `Requests: ${point.request_count}<br/>`;
          tooltip += `Success Rate: ${point.metrics.success_rate ? (point.metrics.success_rate * 100).toFixed(1) + '%' : '—'}<br/>`;
          
          if (model.type === 'text') {
            tooltip += `TPS (Avg): ${point.metrics.tps_avg ? point.metrics.tps_avg.toFixed(1) + ' tok/s' : '—'}<br/>`;
            tooltip += `TPS (P90): ${point.metrics.tps_p90 ? point.metrics.tps_p90.toFixed(1) + ' tok/s' : '—'}<br/>`;
          } else {
            tooltip += `Duration (P50): ${point.metrics.duration_p50_ms ? point.metrics.duration_p50_ms.toFixed(0) + 'ms' : '—'}<br/>`;
            tooltip += `Duration (P90): ${point.metrics.duration_p90_ms ? point.metrics.duration_p90_ms.toFixed(0) + 'ms' : '—'}<br/>`;
          }
          
          tooltip += `Status: ${point.status_overall}`;
          if (point.no_data_copied) {
            tooltip += ' (copied)';
          }
          
          return tooltip;
        }
      },
      legend: {
        data: [primaryMetricName, 'Success Rate (%)', 'Requests'],
        top: 30
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        top: 80,
        containLabel: true
      },
      xAxis: [
        {
          type: 'time',
          boundaryGap: false,
          axisLabel: {
            formatter: function(value: number) {
              return formatTimestamp(new Date(value)).split(' ')[1]; // Show only time part
            }
          }
        }
      ],
      yAxis: [
        {
          type: 'value',
          name: primaryMetricName,
          position: 'left',
          axisLabel: {
            formatter: `{value} ${primaryMetricUnit}`
          }
        },
        {
          type: 'value',
          name: 'Success Rate (%)',
          position: 'right',
          min: 0,
          max: 100,
          axisLabel: {
            formatter: '{value}%'
          }
        },
        {
          type: 'value',
          name: 'Requests',
          position: 'right',
          offset: 80
        }
      ],
      series: [
        {
          name: primaryMetricName,
          type: 'line',
          yAxisIndex: 0,
          data: timestamps.map((time, index) => [time, primaryMetricData[index]]),
          smooth: true,
          lineStyle: {
            width: 2,
            color: '#3b82f6'
          },
          itemStyle: {
            color: '#3b82f6'
          },
          connectNulls: false
        },
        {
          name: 'Success Rate (%)',
          type: 'line',
          yAxisIndex: 1,
          data: timestamps.map((time, index) => [time, successRates[index]]),
          smooth: true,
          lineStyle: {
            width: 2,
            color: '#10b981'
          },
          itemStyle: {
            color: '#10b981'
          },
          connectNulls: false
        },
        {
          name: 'Requests',
          type: 'bar',
          yAxisIndex: 2,
          data: timestamps.map((time, index) => [time, requestCounts[index]]),
          itemStyle: {
            color: '#f59e0b',
            opacity: 0.6
          },
          barWidth: '60%'
        }
      ]
    };

    chart.setOption(option);

    // Handle resize
    const handleResize = () => {
      chart.resize();
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
    };
  }, [data, model, height]);

  useEffect(() => {
    return () => {
      if (chartInstance.current) {
        chartInstance.current.dispose();
        chartInstance.current = null;
      }
    };
  }, []);

  if (!data.length) {
    return (
      <div 
        className="flex items-center justify-center bg-gray-50 rounded-lg border-2 border-dashed border-gray-300"
        style={{ height }}
      >
        <p className="text-gray-500">No data available</p>
      </div>
    );
  }

  return (
    <div 
      ref={chartRef} 
      style={{ width: '100%', height }}
      className="rounded-lg border border-gray-200"
    />
  );
};