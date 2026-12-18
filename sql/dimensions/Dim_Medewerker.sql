CREATE OR REPLACE VIEW wijzer_staging.Dim_Medewerker AS
SELECT DISTINCT
    trimBoth(GUID) AS Medewerker_ID
  , trimBoth(Medewerker) AS Medewerkernummer
  , trimBoth(Werkgever) AS Werkgever_ID
  , trimBoth(Soort_medewerker_code) AS Medewerkersoort_Code
  , trimBoth(Soort_medewerker) AS Medewerkersoort
  , toDate32(nullIf(substring(trimBoth(Datum_in_dienst), 1, 10), '')) AS Datum_In_Dienst
  , toDate32(nullIf(substring(trimBoth(Datum_uit_dienst), 1, 10), '')) AS Datum_Uit_Dienst
FROM wijzer_staging.afas_medewerker_actueel;
