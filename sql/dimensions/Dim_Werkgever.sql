CREATE OR REPLACE VIEW wijzer_staging.Dim_Werkgever
(
    `Werkgever_ID` Nullable(String)
  , `Werkgever_Naam` Nullable(String)
)
AS SELECT DISTINCT
    trimBoth(Werkgever) AS Werkgever_ID
  , trimBoth(Naam_werkgever) AS Werkgever_Naam
FROM wijzer_staging.afas_medewerker_actueel;
