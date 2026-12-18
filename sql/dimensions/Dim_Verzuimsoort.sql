CREATE OR REPLACE VIEW wijzer_staging.Dim_Verzuimsoort
(
    `Verzuimsoort_ID` String
  , `Verzuimsoort` String
)
AS SELECT DISTINCT
    coalesce(nullIf(trimBoth(Verzuimsoort), ''), 'UNKNOWN') AS Verzuimsoort_ID
  , coalesce(nullIf(trimBoth(Verzuimsoort), ''), 'Onbekend') AS Verzuimsoort
FROM wijzer_staging.afas_medewerker_verzuimverloop;
