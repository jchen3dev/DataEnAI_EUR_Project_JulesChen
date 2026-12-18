CREATE OR REPLACE VIEW wijzer_staging.Dim_Functie
(
    `Functie_ID` Nullable(String)
  , `Omschrijving` Nullable(String)
  , `functiegroep` String
)
AS SELECT DISTINCT
    Functie AS Functie_ID
  , Omschrijving
  , multiIf(
        (Omschrijving IN ('Adjunct directeur A12', 'Directeur D13', 'Directeur D14', 'Voorzitter College van Bestuur')), 'Management & Bestuur'
      , (Omschrijving IN ('Leraar', 'Leraar LB', 'Leraar LC', 'Leraar LD', 'Leraar (zij-instroom)', 'Leraar in opleiding')), 'Leerkrachten'
      , (Omschrijving IN ('Leraar ondersteuner A', 'Leraar ondersteuner B', 'Leerkrachtondersteuner A', 'Leerkrachtondersteuner B', 'Onderwijsassistent A', 'Onderwijsassistent B', 'Onderwijsassistent C', 'Medewerker onderwijsondersteuning A', 'Medewerker onderwijsondersteuning B', 'Medewerker onderwijsondersteuner C')), 'Onderwijsondersteuning'
      , (Omschrijving IN ('Kwaliteitscoördinator B', 'Kwaliteitscoördinator C', 'Gedragswetenschapper (Orthopedagoog) A', 'Gedragswetenschapper B', 'Logopedist A', 'Logopedist B')), 'Specialisten'
      , (Omschrijving IN ('Stafmedewerker A', 'Stafmedewerker B', 'Stafmedewerker C', 'Stafmedewerker E', 'Stafadviseur A', 'Stafadviseur B', 'Stafadviseur C', 'Staffunctionaris D', 'Staffunctionaris E')), 'Staf & Advies'
      , (Omschrijving IN ('Brugfunctionaris B', 'Brugfunctionaris C', 'Combi Brugfunctionaris', 'Combi-brugfunctionaris B', 'Coördinator familiecentrum')), 'Sociaal-maatschappelijke ondersteuning'
      , (Omschrijving IN ('Concierge A', 'Concierge B', 'Assistent Conciërge')), 'Facilitair'
      , (Omschrijving IN ('Stagiaire', 'Vrijwilliger', 'PNIL medewerker')), 'Tijdelijk / Extern'
      , 'Overig'
    ) AS functiegroep
FROM wijzer_staging.afas_medewerker_functie
WHERE (Functie IS NOT NULL) AND (trimBoth(Functie) != '');
