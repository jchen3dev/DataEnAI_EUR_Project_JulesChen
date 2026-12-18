CREATE OR REPLACE VIEW wijzer_staging.Fact_Personeelsbestand AS
WITH
    toDate(now('Europe/Amsterdam')) AS vandaag
  , peildata AS
    (
        SELECT Datum AS peil
        FROM wijzer_staging.Dim_Datum
        WHERE Datum <= vandaag AND (IsMaandEinde = 1 OR Datum = vandaag)
    )
  , posities AS
    (
        SELECT c.*, peil
        FROM wijzer_staging.Fact_Contracten AS c
        CROSS JOIN peildata
        WHERE peil >= Begindatum AND (isNull(Einddatum) OR peil <= Einddatum)
    )
  , roosters AS
    (
        SELECT Medewerker_ID, Dienstverband_ID, peil, Aantal_FTE, Uren_Per_Week
        FROM wijzer_staging.Fact_Rooster
        CROSS JOIN peildata
        WHERE peil >= Begindatum AND (isNull(Einddatum) OR peil <= Einddatum)
    )
  , functies AS
    (
        SELECT Medewerker_ID, Dienstverband_ID, peil, Functie_ID, Organisatie_ID
        FROM wijzer_staging.Fact_Functiehistorie
        CROSS JOIN peildata
        WHERE peil >= Begindatum AND (isNull(Einddatum) OR peil <= Einddatum)
    )
  , organisaties AS
    (
        SELECT Organisatie_ID, Organisatieversie_ID, peil
        FROM wijzer_staging.Dim_Organisatie
        CROSS JOIN peildata
        WHERE peil >= Geldig_Vanaf AND (isNull(Geldig_Tot_En_Met) OR peil <= Geldig_Tot_En_Met)
    )
SELECT
    toYYYYMMDD(p.peil) AS Datum_ID
  , p.peil AS Peildatum
  , p.peil = toLastDayOfMonth(p.peil) AS IsMaandEinde
  , p.Medewerker_ID AS Medewerker_ID
  , p.Dienstverband_ID AS Dienstverband_ID
  , p.Werkgever_ID AS Werkgever_ID
  , p.Contracttype_ID AS Contracttype_ID
  , f.Functie_ID AS Functie_ID
  , f.Organisatie_ID AS Organisatie_ID
  , o.Organisatieversie_ID AS Organisatieversie_ID
  , r.Aantal_FTE AS Aantal_FTE
  , r.Uren_Per_Week AS Uren_Per_Week
  , age('month', m.Datum_In_Dienst, p.peil) AS Dienstmaanden
  , age('year', m.Datum_In_Dienst, p.peil) AS Dienstjaren
  , dateDiff('day', p.peil, m.Datum_Uit_Dienst) BETWEEN 1 AND 90 AS UitDienstBinnen90Dagen
  , isNull(r.Aantal_FTE) OR isNull(f.Functie_ID) OR isNull(o.Organisatieversie_ID) AS OnvolledigeToewijzing
FROM posities AS p
INNER JOIN wijzer_staging.Dim_Medewerker AS m ON m.Medewerker_ID = p.Medewerker_ID
LEFT JOIN roosters AS r ON r.Medewerker_ID = p.Medewerker_ID AND r.Dienstverband_ID = p.Dienstverband_ID AND r.peil = p.peil
LEFT JOIN functies AS f ON f.Medewerker_ID = p.Medewerker_ID AND f.Dienstverband_ID = p.Dienstverband_ID AND f.peil = p.peil
LEFT JOIN organisaties AS o ON o.Organisatie_ID = f.Organisatie_ID AND o.peil = p.peil
WHERE p.peil >= m.Datum_In_Dienst AND (isNull(m.Datum_Uit_Dienst) OR p.peil <= m.Datum_Uit_Dienst);
