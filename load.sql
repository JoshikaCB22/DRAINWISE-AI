\set ON_ERROR_STOP on
BEGIN;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TABLE IF NOT EXISTS segment (
    snapshot timestamptz NOT NULL,
    id text NOT NULL,
    area text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('road','channel')),
    osm_way bigint NOT NULL,
    first_node bigint NOT NULL,
    last_node bigint NOT NULL,
    name text,
    geom geometry(LineString,4326) NOT NULL CHECK (ST_IsValid(geom) AND ST_Length(geom)>0),
    PRIMARY KEY(snapshot,id)
);
CREATE INDEX IF NOT EXISTS segment_map ON segment USING gist(geom);
CREATE TABLE IF NOT EXISTS drainage_observation (
    snapshot timestamptz NOT NULL,
    id text NOT NULL,
    observed_at timestamptz NOT NULL,
    evidence text NOT NULL CHECK(evidence IN ('estimated','verified')),
    source text NOT NULL CHECK(trim(source)<>''),
    capacity_m3_s numeric CHECK(capacity_m3_s >= 0 AND capacity_m3_s < 'Infinity'::numeric),
    blockage_pct numeric CHECK(blockage_pct BETWEEN 0 AND 100),
    CHECK (capacity_m3_s IS NOT NULL OR blockage_pct IS NOT NULL),
    FOREIGN KEY(snapshot,id) REFERENCES segment,
    PRIMARY KEY(snapshot,id,observed_at,evidence,source)
);
CREATE TEMP TABLE incoming ON COMMIT DROP AS
SELECT jsonb_array_elements(pg_read_file('/extracts/' ||
    CASE WHEN :'area' IN ('Velachery','Pallikaranai','Madipakkam') THEN :'area' ELSE 'invalid' END
    || '.geojson')::jsonb->'features') AS f;
INSERT INTO segment
SELECT (p->>'snapshot')::timestamptz, f->>'id', p->>'area', p->>'kind',
       (p->>'osm_way')::bigint, (p->>'first_node')::bigint, (p->>'last_node')::bigint,
       p->>'name', ST_GeomFromGeoJSON(f->'geometry')
FROM incoming CROSS JOIN LATERAL (SELECT f->'properties' AS p) props
ON CONFLICT DO NOTHING;
SELECT area,snapshot,kind,count(*) AS segments,count(name) AS named
FROM segment WHERE area=:'area' GROUP BY area,snapshot,kind;
COMMIT;
