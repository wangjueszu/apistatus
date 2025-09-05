// API Response Types

export interface MetricsData {
  success_rate?: number;
  tps_avg?: number;
  tps_p90?: number;
  duration_p50_ms?: number;
  duration_p90_ms?: number;
  use_time_p50_ms?: number;
  use_time_p90_ms?: number;
}

export interface LatestSnapshot {
  snapshot_time: string;
  status_overall: 'OK' | 'Degraded' | 'Incident' | 'Unknown';
  no_data_copied: boolean;
  request_count?: number;
  success_count?: number;
  metrics: MetricsData;
}

export interface ModelInfo {
  id: number;
  name: string;
  display_name: string;
  type: 'text' | 'media';
}

export interface ModelSummary extends ModelInfo {
  default_group_id?: number;
  latest?: LatestSnapshot;
}

export interface ModelListResponse {
  models: ModelSummary[];
}

export interface GroupLatest {
  group_id: number;
  group_name: string;
  latest?: LatestSnapshot;
}

export interface ModelDetailResponse {
  model: ModelInfo;
  groups: GroupLatest[];
}

export interface TimeSeriesPoint {
  t: string;
  request_count: number;
  success_count: number;
  status_overall: 'OK' | 'Degraded' | 'Incident' | 'Unknown';
  no_data_copied: boolean;
  metrics: MetricsData;
}

export interface TimeSeriesMeta {
  interval: string;
  missing: boolean;
}

export interface TimeSeriesResponse {
  points: TimeSeriesPoint[];
  meta: TimeSeriesMeta;
}

// Admin Types

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  token: string;
  expires_in: number;
}

export interface UserInfo {
  id: number;
  username: string;
  role: string;
  created_at: string;
}

export interface ModelResponse {
  id: number;
  name: string;
  type: string;
  display_name?: string;
  is_active: boolean;
  created_at: string;
}

export interface GroupResponse {
  id: number;
  name: string;
  provider?: string;
  display_name?: string;
  is_active: boolean;
  created_at: string;
}

export interface ThresholdResponse {
  id: number;
  model_id?: number;
  group_id?: number;
  metric: string;
  warn?: number;
  incident?: number;
  compare_op: string;
}

export interface DataSourceResponse {
  id: number;
  name: string;
  db_type: string;
  host: string;
  port: number;
  database: string;
  username: string;
  options_json: Record<string, any>;
  is_active: boolean;
  created_at: string;
}

export interface ConfigResponse {
  models: ModelResponse[];
  groups: GroupResponse[];
  thresholds: ThresholdResponse[];
  data_sources: DataSourceResponse[];
}