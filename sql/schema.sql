-- One verified snapshot per database. The original files remain private.
CREATE TABLE source_run (
    run_id VARCHAR PRIMARY KEY, vintage VARCHAR NOT NULL,
    parquet_sha256 VARCHAR NOT NULL, calendar_sha256 VARCHAR NOT NULL,
    built_utc TIMESTAMPTZ NOT NULL
);
CREATE TABLE industry (
    code VARCHAR PRIMARY KEY, label VARCHAR NOT NULL UNIQUE
);
CREATE TABLE weighting (
    code VARCHAR PRIMARY KEY, label VARCHAR NOT NULL UNIQUE
);
CREATE TABLE trading_session (trade_date DATE PRIMARY KEY);
CREATE TABLE daily_return (
    trade_date DATE REFERENCES trading_session(trade_date),
    industry VARCHAR REFERENCES industry(code),
    weighting VARCHAR REFERENCES weighting(code),
    return_pct DOUBLE NOT NULL CHECK (isfinite(return_pct) AND return_pct >= -100
                                     AND return_pct NOT IN (-99.99,-999)),
    return_decimal DOUBLE NOT NULL CHECK (isfinite(return_decimal)),
    run_id VARCHAR NOT NULL REFERENCES source_run(run_id),
    PRIMARY KEY (trade_date,industry,weighting),
    CHECK (abs(return_decimal * 100 - return_pct) <= 1e-10)
);
CREATE TABLE quality_check (
    run_id VARCHAR REFERENCES source_run(run_id),
    test_name VARCHAR, violations BIGINT NOT NULL CHECK (violations>=0),
    PRIMARY KEY(run_id,test_name)
);
-- Labels are abbreviated from the French 10-industry SIC definitions.
INSERT INTO industry VALUES
('NoDur','Consumer nondurables'),('Durbl','Consumer durables'),
('Manuf','Manufacturing'),('Enrgy','Oil, gas and coal'),
('HiTec','Business equipment and technology'),('Telcm','Telephone and television transmission'),
('Shops','Wholesale, retail and selected services'),('Hlth','Healthcare, equipment and drugs'),
('Utils','Utilities'),('Other','Other industries including finance');
INSERT INTO weighting VALUES ('VW','Value-weighted'),('EW','Equal-weighted');
CREATE VIEW study_returns AS
SELECT d.trade_date,d.industry,i.label,d.return_pct,d.return_decimal
FROM daily_return d JOIN industry i ON i.code=d.industry WHERE d.weighting='VW';
CREATE VIEW reference_returns AS
SELECT d.trade_date,d.industry,i.label,d.return_pct,d.return_decimal
FROM daily_return d JOIN industry i ON i.code=d.industry WHERE d.weighting='EW';
CREATE VIEW annual_coverage AS
SELECT year(trade_date) AS study_year,industry,weighting,count(*) AS sessions
FROM daily_return GROUP BY ALL;
