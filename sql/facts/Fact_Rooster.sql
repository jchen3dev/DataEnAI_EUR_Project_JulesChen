CREATE OR REPLACE VIEW wijzer_staging.Fact_Rooster AS
WITH
    toDate32(substring(Begindatum_rooster, 1, 10)) AS begin_d
  , toDate32(nullIf(substring(Einddatum_rooster, 1, 10), '')) AS eind_d
  , toDate(now('Europe/Amsterdam')) AS peildag
SELECT
    trimBoth(GUID) AS Medewerker_ID
  , trimBoth(Dienstverband) AS Dienstverband_ID
  , toYYYYMMDD(begin_d) AS Begindatum_ID
  , toYYYYMMDD(eind_d) AS Einddatum_ID
  , begin_d AS Begindatum
  , eind_d AS Einddatum
  , begin_d <= peildag AND (isNull(eind_d) OR eind_d >= peildag) AS IsActief
  , toFloat64OrNull(replaceAll(Aantal_FTE, ',', '.')) AS Aantal_FTE
  , toFloat64OrNull(replaceAll(Aantal_uren_per_week, ',', '.')) AS Uren_Per_Week
  , toFloat64OrNull(replaceAll(Partime, ',', '.')) AS Parttime_Percentage
FROM wijzer_staging.afas_medewerker_rooster;
