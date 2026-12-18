CREATE OR REPLACE VIEW wijzer_staging.Fact_In_Door_Uitstroom AS
SELECT
    toYYYYMMDD(d) AS Datum_ID
  , d AS Mutatiedatum
  , id AS Medewerker_ID
  , dv AS Dienstverband_ID
  , soort AS Mutatiesoort
  , d > toDate(now('Europe/Amsterdam')) AS IsGepland
  , oud_f AS Vorige_Functie_ID
  , nieuw_f AS Functie_ID
  , oud_o AS Vorige_Organisatie_ID
  , nieuw_o AS Organisatie_ID
  , toUInt8(1) AS Aantal_Mutaties
  , multiIf(soort = 'Instroom', 1, soort = 'Uitstroom', -1, 0) AS Netto_Mutatie
FROM
(
    SELECT
        Datum_In_Dienst AS d
      , Medewerker_ID AS id
      , CAST(NULL AS Nullable(String)) AS dv
      , 'Instroom' AS soort
      , NULL AS oud_f
      , NULL AS nieuw_f
      , NULL AS oud_o
      , NULL AS nieuw_o
    FROM wijzer_staging.Dim_Medewerker
    WHERE isNotNull(Datum_In_Dienst)
    UNION ALL
    SELECT
        Datum_Uit_Dienst, Medewerker_ID, NULL, 'Uitstroom', NULL, NULL, NULL, NULL
    FROM wijzer_staging.Dim_Medewerker
    WHERE isNotNull(Datum_Uit_Dienst)
    UNION ALL
    SELECT
        Begindatum, Medewerker_ID, Dienstverband_ID, 'Doorstroom'
      , vorige_f, Functie_ID, vorige_o, Organisatie_ID
    FROM
    (
        SELECT
            *
          , lagInFrame(Functie_ID) OVER w AS vorige_f
          , lagInFrame(Organisatie_ID) OVER w AS vorige_o
          , lagInFrame(Einddatum) OVER w AS vorige_e
        FROM wijzer_staging.Fact_Functiehistorie
        WINDOW w AS (PARTITION BY Medewerker_ID, Dienstverband_ID ORDER BY Begindatum)
    )
    WHERE addDays(vorige_e, 1) = Begindatum
      AND (vorige_f != Functie_ID OR vorige_o != Organisatie_ID)
);
