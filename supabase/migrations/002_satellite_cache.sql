-- Satellite cache table for storing GEE extraction results
CREATE TABLE IF NOT EXISTS satellite_cache (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    coordinates_hash VARCHAR(64) UNIQUE NOT NULL,
    coordinates JSONB NOT NULL,
    date_start TIMESTAMPTZ NOT NULL,
    date_end TIMESTAMPTZ NOT NULL,
    features JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ DEFAULT NOW() + INTERVAL '7 days'
);

-- Index for cache lookups
CREATE INDEX IF NOT EXISTS idx_satellite_cache_hash
    ON satellite_cache(coordinates_hash);

-- Index for expiration cleanup
CREATE INDEX IF NOT EXISTS idx_satellite_cache_expires
    ON satellite_cache(expires_at);

-- Comment
COMMENT ON TABLE satellite_cache IS 'Cache for Google Earth Engine satellite feature extraction results';
COMMENT ON COLUMN satellite_cache.coordinates_hash IS 'SHA-256 hash of coordinates + dates + features for cache lookup';
COMMENT ON COLUMN satellite_cache.expires_at IS 'Cache expiration timestamp (7 days default)';
