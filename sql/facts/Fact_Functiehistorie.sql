CREATE OR REPLACE VIEW wijzer_staging.Fact_Functiehistorie AS
WITH
    toDate32(substring(Begindatum_functie, 1, 10)) AS begin_d
  , toDate32(nullIf(substring(Einddatum_functie, 1, 10), '')) AS eind_d
  , toDate(now('Europe/Amsterdam')) AS peildag
SELECT
    trimBoth(GUID) AS Medewerker_ID
  , trimBoth(Dienstverband) AS Dienstverband_ID
  , toYYYYMMDD(begin_d) AS Begindatum_ID
  , toYYYYMMDD(eind_d) AS Einddatum_ID
  , begin_d AS Begindatum
  , eind_d AS Einddatum
  , begin_d <= peildag AND (isNull(eind_d) OR eind_d >= peildag) AS IsActief
  , trimBoth(Functie) AS Functie_ID
  , trimBoth(Organisatorische_eenheid) AS Organisatie_ID
  , dateDiff('day', begin_d, eind_d) + 1 AS Functieduur_Dagen
FROM wijzer_staging.afas_medewerker_functie;
