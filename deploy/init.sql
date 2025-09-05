-- Initialize database with sample data

-- Sample models
INSERT IGNORE INTO models (name, type, display_name, is_active) VALUES
('gpt-4o', 'text', 'GPT-4 Omni', TRUE),
('gpt-4o-mini', 'text', 'GPT-4 Omni Mini', TRUE),
('claude-3-5-sonnet', 'text', 'Claude 3.5 Sonnet', TRUE),
('dall-e-3', 'media', 'DALL-E 3', TRUE),
('midjourney', 'media', 'Midjourney', TRUE);

-- Sample groups
INSERT IGNORE INTO model_groups (name, display_name, provider, is_active) VALUES
('default', 'Default', NULL, TRUE),
('azure', 'Microsoft Azure', 'azure', TRUE),
('openai', 'OpenAI', 'openai', TRUE),
('openai_premium', 'OpenAI Premium', 'openai', TRUE),
('anthropic', 'Anthropic', 'anthropic', TRUE);

-- Sample model-group mappings
INSERT IGNORE INTO model_group_map (model_id, group_id)
SELECT m.id, g.id FROM models m, model_groups g 
WHERE m.name IN ('gpt-4o', 'gpt-4o-mini') AND g.name IN ('default', 'azure', 'openai', 'openai_premium');

INSERT IGNORE INTO model_group_map (model_id, group_id)
SELECT m.id, g.id FROM models m, model_groups g 
WHERE m.name = 'claude-3-5-sonnet' AND g.name IN ('default', 'anthropic');

INSERT IGNORE INTO model_group_map (model_id, group_id)
SELECT m.id, g.id FROM models m, model_groups g 
WHERE m.name IN ('dall-e-3', 'midjourney') AND g.name IN ('default', 'openai');

-- Sample thresholds
INSERT IGNORE INTO thresholds (model_id, group_id, metric, warn, incident, compare_op) VALUES
-- Global text model thresholds
(NULL, NULL, 'success_rate', 0.98, 0.90, '>='),
(NULL, NULL, 'tps_avg', 40, 20, '>='),
(NULL, NULL, 'tps_p90', 30, 15, '>='),
-- Global media model thresholds
(NULL, NULL, 'duration_p50_ms', 10000, 20000, '<='),
(NULL, NULL, 'duration_p90_ms', 15000, 30000, '<=');

-- Sample admin user (password: admin123)
INSERT IGNORE INTO admin_users (username, password_hash, role) VALUES
('admin', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj.4MnrMXyWG', 'admin');