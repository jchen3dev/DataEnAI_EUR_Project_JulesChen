CREATE OR REPLACE VIEW wijzer_staging.Dim_Contract AS
SELECT DISTINCT
    coalesce(nullIf(trimBoth(Type_contract_code), ''), 'UNKNOWN') AS Contracttype_ID
  , coalesce(nullIf(trimBoth(Type_contract), ''), 'Onbekend') AS Contracttype
FROM wijzer_staging.afas_medewerker_contracten;
