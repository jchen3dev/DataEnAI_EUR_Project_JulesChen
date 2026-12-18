CREATE OR REPLACE VIEW wijzer_monitoring.employee_checks
DEFINER = CURRENT_USER SQL SECURITY DEFINER AS
WITH batches AS (
    SELECT batch_id, max(loaded_at) AS loaded, count() AS n
    FROM wijzer_raw.afas_medewerker_actueel
    GROUP BY batch_id ORDER BY loaded DESC, batch_id DESC LIMIT 2
), summary AS (
    SELECT count() AS batch_count, argMax(n, tuple(loaded, batch_id)) AS latest,
           argMin(n, tuple(loaded, batch_id)) AS previous, max(loaded) AS last_seen
    FROM batches
)
SELECT
    toUInt8(count() = 0 OR uniqExact(Medewerker_ID) != count()
        OR countIf(empty(trimBoth(ifNull(Medewerker_ID,'')))) > 0) AS key_issue,
    toUInt8(countIf(isNull(Datum_In_Dienst) OR Datum_In_Dienst > Datum_Uit_Dienst) > 0) AS date_issue,
    (SELECT multiIf(batch_count = 0 OR last_seen < now() - INTERVAL 8 DAY, 'stale',
        batch_count < 2, 'baseline_missing', abs(toFloat64(latest) - previous) > previous * 0.05,
        'review', 'stable') FROM summary) AS volume
FROM wijzer_reporting.Dim_Medewerker;
CREATE USER IF NOT EXISTS monitor IDENTIFIED WITH sha256_password BY {password:String};
GRANT SELECT ON wijzer_monitoring.employee_checks TO monitor;
