-- Kolmogorov Complexity Language Benchmark Schema
-- Designed for high-throughput concurrent PostgreSQL ingestion and Parquet mirror exports.

CREATE TABLE IF NOT EXISTS languages (
    slug TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    family TEXT,
    paradigms TEXT[] NOT NULL DEFAULT '{}',
    year_appeared INTEGER,
    status TEXT NOT NULL DEFAULT 'mainstream'
        CHECK (status IN ('mainstream', 'historical', 'esoteric', 'experimental')),
    is_experimental BOOLEAN NOT NULL DEFAULT FALSE,
    extensions TEXT[] NOT NULL DEFAULT '{}',
    source_catalogs TEXT[] NOT NULL DEFAULT '{}',
    homepage_url TEXT,
    repo_url TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_languages_status ON languages (status);
CREATE INDEX IF NOT EXISTS idx_languages_experimental ON languages (is_experimental) WHERE is_experimental = TRUE;
CREATE INDEX IF NOT EXISTS idx_languages_paradigms ON languages USING GIN (paradigms);
CREATE INDEX IF NOT EXISTS idx_languages_sources ON languages USING GIN (source_catalogs);

CREATE TABLE IF NOT EXISTS challenges (
    slug TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    complexity_tier SMALLINT NOT NULL CHECK (complexity_tier BETWEEN 1 AND 5),
    description TEXT NOT NULL,
    rosetta_task TEXT,
    spec_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_challenges_tier ON challenges (complexity_tier);
CREATE INDEX IF NOT EXISTS idx_challenges_category ON challenges (category);

CREATE TABLE IF NOT EXISTS solutions (
    id BIGSERIAL PRIMARY KEY,
    language_slug TEXT NOT NULL REFERENCES languages (slug) ON DELETE CASCADE,
    challenge_slug TEXT NOT NULL REFERENCES challenges (slug) ON DELETE CASCADE,
    variant TEXT NOT NULL DEFAULT 'idiomatic'
        CHECK (variant IN ('idiomatic', 'golf', 'parallel', 'verified', 'rosetta')),
    source_origin TEXT NOT NULL DEFAULT 'seed',
    source_hash TEXT NOT NULL,
    source_code TEXT NOT NULL,
    verified BOOLEAN NOT NULL DEFAULT FALSE,
    compiler_version TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (language_slug, challenge_slug, variant, source_hash)
);

CREATE INDEX IF NOT EXISTS idx_solutions_lang ON solutions (language_slug);
CREATE INDEX IF NOT EXISTS idx_solutions_challenge ON solutions (challenge_slug);
CREATE INDEX IF NOT EXISTS idx_solutions_lang_challenge ON solutions (language_slug, challenge_slug);

CREATE TABLE IF NOT EXISTS complexity_metrics (
    solution_id BIGINT PRIMARY KEY REFERENCES solutions (id) ON DELETE CASCADE,
    measured_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    raw_bytes INTEGER NOT NULL,
    raw_chars INTEGER NOT NULL,
    non_ws_bytes INTEGER NOT NULL,
    loc INTEGER NOT NULL,
    sloc INTEGER NOT NULL,
    token_count INTEGER NOT NULL,
    unique_tokens INTEGER NOT NULL,
    halstead_volume DOUBLE PRECISION NOT NULL,
    shannon_entropy_bits DOUBLE PRECISION NOT NULL,
    zlib_bytes INTEGER NOT NULL,
    lzma_bytes INTEGER NOT NULL,
    zstd_bytes INTEGER NOT NULL,
    brotli_bytes INTEGER NOT NULL,
    boilerplate_delta_lzma_bytes INTEGER NOT NULL,
    compression_ratio_lzma DOUBLE PRECISION NOT NULL,
    compressor_versions JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS benchmark_runs (
    id BIGSERIAL PRIMARY KEY,
    run_label TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    solutions_measured BIGINT NOT NULL DEFAULT 0,
    languages_covered INTEGER NOT NULL DEFAULT 0,
    challenges_covered INTEGER NOT NULL DEFAULT 0,
    notes TEXT,
    config JSONB NOT NULL DEFAULT '{}'::jsonb
);

-- Per-challenge baseline (minimum and median compressed upper-bound K across languages)
CREATE OR REPLACE VIEW v_challenge_baselines AS
SELECT
    s.challenge_slug,
    c.title,
    c.category,
    c.complexity_tier,
    COUNT(*)::INT AS solution_count,
    COUNT(DISTINCT s.language_slug)::INT AS language_count,
    MIN(m.lzma_bytes) AS min_lzma_bytes,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY m.lzma_bytes) AS median_lzma_bytes,
    MIN(m.boilerplate_delta_lzma_bytes) AS min_delta_lzma_bytes,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY m.boilerplate_delta_lzma_bytes) AS median_delta_lzma_bytes,
    MIN(m.non_ws_bytes) AS min_non_ws_bytes,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY m.non_ws_bytes) AS median_non_ws_bytes
FROM solutions s
JOIN challenges c ON c.slug = s.challenge_slug
JOIN complexity_metrics m ON m.solution_id = s.id
GROUP BY s.challenge_slug, c.title, c.category, c.complexity_tier;

-- Per-language Kolmogorov complexity distribution across challenges
CREATE OR REPLACE VIEW v_language_complexity_distribution AS
SELECT
    l.slug AS language_slug,
    l.name AS language_name,
    l.status,
    l.is_experimental,
    l.paradigms,
    COUNT(m.solution_id)::INT AS solutions_measured,
    COUNT(DISTINCT s.challenge_slug)::INT AS challenges_covered,
    ROUND(AVG(m.raw_bytes)::NUMERIC, 2) AS avg_raw_bytes,
    ROUND(AVG(m.non_ws_bytes)::NUMERIC, 2) AS avg_non_ws_bytes,
    ROUND(AVG(m.lzma_bytes)::NUMERIC, 2) AS avg_lzma_bytes,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY m.lzma_bytes)::NUMERIC, 2) AS median_lzma_bytes,
    ROUND(STDDEV_POP(m.lzma_bytes)::NUMERIC, 2) AS stddev_lzma_bytes,
    ROUND(PERCENTILE_CONT(0.1) WITHIN GROUP (ORDER BY m.lzma_bytes)::NUMERIC, 2) AS p10_lzma_bytes,
    ROUND(PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY m.lzma_bytes)::NUMERIC, 2) AS p90_lzma_bytes,
    ROUND(AVG(m.zstd_bytes)::NUMERIC, 2) AS avg_zstd_bytes,
    ROUND(AVG(m.brotli_bytes)::NUMERIC, 2) AS avg_brotli_bytes,
    ROUND(AVG(m.boilerplate_delta_lzma_bytes)::NUMERIC, 2) AS avg_delta_lzma_bytes,
    ROUND(AVG(m.halstead_volume)::NUMERIC, 2) AS avg_halstead_volume,
    ROUND(AVG(m.shannon_entropy_bits)::NUMERIC, 3) AS avg_shannon_entropy_bits,
    ROUND(REGR_SLOPE(m.lzma_bytes, c.complexity_tier)::NUMERIC, 3) AS tier_lzma_slope,
    ROUND(REGR_INTERCEPT(m.lzma_bytes, c.complexity_tier)::NUMERIC, 3) AS tier_lzma_intercept
FROM languages l
JOIN solutions s ON s.language_slug = l.slug
JOIN challenges c ON c.slug = s.challenge_slug
JOIN complexity_metrics m ON m.solution_id = s.id
GROUP BY l.slug, l.name, l.status, l.is_experimental, l.paradigms;

-- Relative Kolmogorov ratio: how compact a language is relative to the challenge's median/best
CREATE OR REPLACE VIEW v_language_relative_scores AS
WITH per_pair AS (
    SELECT
        s.language_slug,
        s.challenge_slug,
        MIN(m.lzma_bytes)::DOUBLE PRECISION AS best_lang_lzma,
        MIN(m.boilerplate_delta_lzma_bytes)::DOUBLE PRECISION AS best_lang_delta,
        MIN(m.non_ws_bytes)::DOUBLE PRECISION AS best_lang_non_ws
    FROM solutions s
    JOIN complexity_metrics m ON m.solution_id = s.id
    GROUP BY s.language_slug, s.challenge_slug
)
SELECT
    p.language_slug,
    l.name AS language_name,
    l.is_experimental,
    COUNT(*)::INT AS challenges_compared,
    ROUND(AVG(p.best_lang_lzma / NULLIF(b.median_lzma_bytes, 0))::NUMERIC, 4) AS mean_ratio_vs_median_lzma,
    ROUND(AVG(p.best_lang_lzma / NULLIF(b.min_lzma_bytes, 0))::NUMERIC, 4) AS mean_ratio_vs_min_lzma,
    ROUND(STDDEV_POP(p.best_lang_lzma / NULLIF(b.median_lzma_bytes, 0))::NUMERIC, 4) AS stddev_ratio_vs_median_lzma,
    ROUND(AVG(p.best_lang_delta / NULLIF(b.median_delta_lzma_bytes, 0))::NUMERIC, 4) AS mean_ratio_vs_median_delta,
    ROUND(AVG(p.best_lang_non_ws / NULLIF(b.median_non_ws_bytes, 0))::NUMERIC, 4) AS mean_ratio_vs_median_non_ws
FROM per_pair p
JOIN languages l ON l.slug = p.language_slug
JOIN v_challenge_baselines b ON b.challenge_slug = p.challenge_slug
GROUP BY p.language_slug, l.name, l.is_experimental
ORDER BY mean_ratio_vs_median_lzma ASC;
