CREATE OR REPLACE VIEW wijzer_staging.Fact_Contracten AS
WITH
    toDate32(substring(Begindatum_contract, 1, 10)) AS begin_d
  , toDate32(nullIf(substring(Einddatum_contract, 1, 10), '')) AS eind_d
  , toDate(now('Europe/Amsterdam')) AS peildag
SELECT
    trimBoth(GUID) AS Medewerker_ID
  , trimBoth(Dienstverband) AS Dienstverband_ID
  , toYYYYMMDD(begin_d) AS Begindatum_ID
  , toYYYYMMDD(eind_d) AS Einddatum_ID
  , begin_d AS Begindatum
  , eind_d AS Einddatum
  , begin_d <= peildag AND (isNull(eind_d) OR eind_d >= peildag) AS IsActief
  , trimBoth(Werkgever) AS Werkgever_ID
  , coalesce(nullIf(trimBoth(Type_contract_code), ''), 'UNKNOWN') AS Contracttype_ID
  , dateDiff('day', begin_d, eind_d) + 1 AS Contractduur_Dagen
  , toUInt8(1) AS Aantal_Contracten
FROM wijzer_staging.afas_medewerker_contracten;
