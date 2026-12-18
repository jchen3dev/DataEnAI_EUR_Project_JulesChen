CREATE OR REPLACE VIEW wijzer_staging.Dim_Organisatie
(
    `Organisatieversie_ID` Nullable(String)
  , `Organisatie_ID` Nullable(String)
  , `Organisatie_Naam` Nullable(String)
  , `Bovenliggende_Organisatie_ID` Nullable(String)
  , `Leidinggevende_GUID` Nullable(String)
  , `Geldig_Vanaf` Nullable(Date32)
  , `Geldig_Tot_En_Met` Nullable(Date32)
  , `IsActueel` Nullable(UInt8)
)
AS SELECT
    concat(code, '|', toString(vanaf)) AS Organisatieversie_ID
  , code AS Organisatie_ID
  , trimBoth(Omschriving) AS Organisatie_Naam
  , nullIf(trimBoth(ovenliggende_org_eenheid), '') AS Bovenliggende_Organisatie_ID
  , GUID_Leidinggevende AS Leidinggevende_GUID
  , vanaf AS Geldig_Vanaf
  , tot AS Geldig_Tot_En_Met
  , (vanaf <= toDate(now('Europe/Amsterdam'))) AND (isNull(tot) OR (tot >= toDate(now('Europe/Amsterdam')))) AS IsActueel
FROM
(
    SELECT
        trimBoth(organisatie_eenheid) AS code
      , toDate32(substring(Begindatum_organigram, 1, 10)) AS vanaf
      , toDate32(nullIf(substring(Einddatum_organigram, 1, 10), '')) AS tot
      , Omschriving
      , ovenliggende_org_eenheid
      , GUID_Leidinggevende
    FROM wijzer_staging.afas_organigram_details
);
