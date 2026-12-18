CREATE OR REPLACE VIEW wijzer_staging.Fact_Verzuim AS
WITH
    toDate(now('Europe/Amsterdam')) AS peildag
  , greatest(0, dateDiff('day', start_d, least(ifNull(stop_d, peildag), peildag)) + 1) AS dagen
SELECT
    trimBoth(Medewerker_GUID) AS Medewerker_ID
  , trimBoth(Dienstverband) AS Dienstverband_ID
  , Verzuimmelding AS Verzuimmelding_ID
  , soort AS Verzuimsoort_ID
  , toYYYYMMDD(start_d) AS Begindatum_ID
  , toYYYYMMDD(stop_d) AS Einddatum_ID
  , start_d AS Begindatum
  , stop_d AS Einddatum
  , dagen AS Verzuimdagen_Tot_Peildatum
  , nullIf(arrayFirst(x -> dagen >= x.2 AND (isNull(x.3) OR dagen <= x.3),
        (SELECT groupArray(tuple(VerzuimCategorieID, MinDagen, MaxDagen))
         FROM wijzer_staging.Dim_VerzuimCategorie)).1, 0) AS VerzuimCategorieID
  , start_d <= peildag AND (isNull(stop_d) OR stop_d >= peildag) AS IsActief
  , trimBoth(Medewerker_GUID) IN (SELECT Medewerker_ID FROM wijzer_staging.Dim_Medewerker) AS Medewerker_Bekend
  , bronregels AS Aantal_Bronregels
  , toUInt8(1) AS Aantal_Meldingen
FROM
(
    SELECT
        Medewerker_GUID
      , Dienstverband
      , Verzuimmelding
      , min(begindatum) AS start_d
      , max(einddatum) AS stop_d
      , coalesce(nullIf(trimBoth(min(Verzuimsoort)), ''), 'UNKNOWN') AS soort
      , count() AS bronregels
    FROM wijzer_staging.afas_medewerker_verzuimverloop
    GROUP BY Medewerker_GUID, Dienstverband, Verzuimmelding
);
