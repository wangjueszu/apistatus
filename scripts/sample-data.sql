-- Sample data for testing the oneapi.logs table
-- Run this in your oneapi database to create test data

CREATE TABLE IF NOT EXISTS logs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    model_name VARCHAR(128) NOT NULL,
    token_group VARCHAR(128) DEFAULT 'default',
    prompt_tokens BIGINT DEFAULT 0,
    completion_tokens BIGINT DEFAULT 0,
    use_time BIGINT DEFAULT 0,  -- milliseconds
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_success BOOLEAN DEFAULT TRUE,
    http_code INT DEFAULT 200,
    error_code VARCHAR(64)
);

-- Clear existing test data
DELETE FROM logs WHERE model_name LIKE 'test-%';

-- Generate sample data for the last 24 hours
-- GPT-4o with different groups
INSERT INTO logs (model_name, token_group, prompt_tokens, completion_tokens, use_time, created_at, is_success, http_code)
SELECT 
    'gpt-4o',
    CASE 
        WHEN RAND() < 0.4 THEN 'default'
        WHEN RAND() < 0.7 THEN 'azure'
        WHEN RAND() < 0.9 THEN 'openai'
        ELSE 'openai_premium'
    END,
    FLOOR(50 + RAND() * 950),  -- prompt_tokens: 50-1000
    FLOOR(10 + RAND() * 490),  -- completion_tokens: 10-500
    FLOOR(800 + RAND() * 2200), -- use_time: 800-3000ms (good TPS: 20-60)
    DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 1440) MINUTE),
    CASE WHEN RAND() < 0.97 THEN TRUE ELSE FALSE END, -- 97% success rate
    CASE WHEN RAND() < 0.97 THEN 200 ELSE 500 END
FROM 
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t1,
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t2,
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t3,
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t4
LIMIT 2000;

-- GPT-4o-mini with different performance characteristics
INSERT INTO logs (model_name, token_group, prompt_tokens, completion_tokens, use_time, created_at, is_success, http_code)
SELECT 
    'gpt-4o-mini',
    CASE 
        WHEN RAND() < 0.5 THEN 'default'
        WHEN RAND() < 0.8 THEN 'azure'
        ELSE 'openai'
    END,
    FLOOR(30 + RAND() * 470),  -- prompt_tokens: 30-500
    FLOOR(5 + RAND() * 245),   -- completion_tokens: 5-250
    FLOOR(400 + RAND() * 1100), -- use_time: 400-1500ms (faster)
    DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 1440) MINUTE),
    CASE WHEN RAND() < 0.98 THEN TRUE ELSE FALSE END, -- 98% success rate
    CASE WHEN RAND() < 0.98 THEN 200 ELSE 429 END
FROM 
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t1,
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t2,
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t3
LIMIT 1500;

-- Claude 3.5 Sonnet
INSERT INTO logs (model_name, token_group, prompt_tokens, completion_tokens, use_time, created_at, is_success, http_code)
SELECT 
    'claude-3-5-sonnet',
    CASE 
        WHEN RAND() < 0.6 THEN 'default'
        ELSE 'anthropic'
    END,
    FLOOR(40 + RAND() * 860),  -- prompt_tokens: 40-900
    FLOOR(15 + RAND() * 385),  -- completion_tokens: 15-400
    FLOOR(1200 + RAND() * 2800), -- use_time: 1200-4000ms (slower but good quality)
    DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 1440) MINUTE),
    CASE WHEN RAND() < 0.96 THEN TRUE ELSE FALSE END, -- 96% success rate
    CASE WHEN RAND() < 0.96 THEN 200 ELSE 503 END
FROM 
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t1,
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t2,
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4) t3
LIMIT 800;

-- DALL-E 3 (media model - longer generation times)
INSERT INTO logs (model_name, token_group, prompt_tokens, completion_tokens, use_time, created_at, is_success, http_code)
SELECT 
    'dall-e-3',
    CASE 
        WHEN RAND() < 0.7 THEN 'default'
        ELSE 'openai'
    END,
    FLOOR(20 + RAND() * 80),   -- prompt_tokens: 20-100 (short prompts)
    1, -- completion_tokens: 1 (image output)
    FLOOR(8000 + RAND() * 22000), -- use_time: 8-30 seconds
    DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 1440) MINUTE),
    CASE WHEN RAND() < 0.94 THEN TRUE ELSE FALSE END, -- 94% success rate
    CASE WHEN RAND() < 0.94 THEN 200 ELSE 429 END
FROM 
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t1,
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t2
LIMIT 200;

-- Midjourney (media model)
INSERT INTO logs (model_name, token_group, prompt_tokens, completion_tokens, use_time, created_at, is_success, http_code)
SELECT 
    'midjourney',
    'default',
    FLOOR(15 + RAND() * 85),   -- prompt_tokens: 15-100
    1, -- completion_tokens: 1 (image output)
    FLOOR(15000 + RAND() * 45000), -- use_time: 15-60 seconds
    DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 1440) MINUTE),
    CASE WHEN RAND() < 0.92 THEN TRUE ELSE FALSE END, -- 92% success rate
    CASE WHEN RAND() < 0.92 THEN 200 ELSE 500 END
FROM 
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t1,
    (SELECT 1 UNION SELECT 2 UNION SELECT 3) t2
LIMIT 150;

-- Create some incidents/degraded scenarios for recent time
-- Simulate Azure outage 2 hours ago
INSERT INTO logs (model_name, token_group, prompt_tokens, completion_tokens, use_time, created_at, is_success, http_code)
SELECT 
    'gpt-4o',
    'azure',
    FLOOR(50 + RAND() * 950),
    FLOOR(10 + RAND() * 490),
    FLOOR(8000 + RAND() * 12000), -- Very slow response times
    DATE_SUB(NOW(), INTERVAL (120 + FLOOR(RAND() * 30)) MINUTE),
    CASE WHEN RAND() < 0.3 THEN TRUE ELSE FALSE END, -- 30% success rate (incident)
    CASE WHEN RAND() < 0.3 THEN 200 ELSE 503 END
FROM 
    (SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5) t1,
    (SELECT 1 UNION SELECT 2) t2
LIMIT 100;

COMMIT;