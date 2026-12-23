# Data Dictionary

[Dimensions](#dimensions) · [Facts](#facts) · [Raw tables](#raw-tables)

The AFAS pilot retains Dutch field names so each definition can be checked against the SQL. The reporting tables copy the staging views. I checked the view schemas with ClickHouse 25.8 using empty tables built from the [source contracts](../config/sources.json). No employee records are included.

`Nullable(T)` allows a missing value. A flag uses 1 for true and 0 for false. The evaluation date is the date when the view runs. The [key checks](../dags/wijzer_keys.py) enforce the logical keys during publication.

For headcount, count distinct employees on one date. For FTE, sum appointment values on that date only when coverage is complete.

## Dimensions

### Dim_Contract

One row per contract type. [View SQL](../sql/dimensions/Dim_Contract.sql)

**Key** — Contracttype_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Contracttype_ID` | `String` | Contract type code. Missing codes map to UNKNOWN. |
| `Contracttype` | `String` | Contract type label. Missing labels map to Onbekend. |

### Dim_Datum

One row per calendar day from 1990 through 2050. [View SQL](../sql/dimensions/Dim_Datum.sql)

**Key** — Datum_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Datum_ID` | `UInt32` | Calendar key in YYYYMMDD format. |
| `Datum` | `Date` | Calendar date. |
| `Jaar` | `UInt16` | Calendar year. |
| `Kwartaal` | `UInt8` | Calendar quarter from 1 to 4. |
| `JaarKwartaal` | `String` | Year and quarter label. |
| `Maandnummer` | `UInt8` | Calendar month from 1 to 12. |
| `JaarMaand` | `String` | Year and month in YYYY-MM format. |
| `Maandnaam` | `String` | Dutch month name. |
| `ISO_Jaar` | `UInt16` | ISO week year, which can differ from the calendar year. |
| `ISO_Week` | `UInt8` | ISO week number. |
| `Dag` | `UInt8` | Day of the month. |
| `Weekdagnummer` | `UInt8` | Monday is 1 and Sunday is 7. |
| `Dagnaam` | `String` | Dutch weekday name. |
| `DagVanJaar` | `UInt16` | Day number within the year. |
| `IsWeekend` | `UInt8` | Saturday or Sunday. |
| `MaandBegin` | `Date` | First day of the month. |
| `MaandEinde` | `Date` | Last day of the month. |
| `IsMaandBegin` | `UInt8` | Date falls on the first day of a month. |
| `IsMaandEinde` | `UInt8` | Date falls on the last day of a month. |
| `KwartaalBegin` | `Date` | First day of the quarter. |
| `JaarBegin` | `Date` | First day of the calendar year. |
| `IsJaarBegin` | `UInt8` | First day of a calendar year. |
| `IsJaarEinde` | `UInt8` | Last day of a calendar year. |
| `Schooljaar` | `String` | School year starting in August and ending in July. |
| `Schoolmaand` | `UInt8` | Month within the school year, with August as 1. |

### Dim_Functie

One row per job code. [View SQL](../sql/dimensions/Dim_Functie.sql)

**Key** — Functie_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Functie_ID` | `Nullable(String)` | AFAS job code. |
| `Omschrijving` | `Nullable(String)` | Job title supplied by AFAS. |
| `functiegroep` | `String` | Reporting group assigned from the job title. Unmapped titles use Overig. |

### Dim_Medewerker

One row per employee. [View SQL](../sql/dimensions/Dim_Medewerker.sql)

**Key** — Medewerker_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Medewerker_ID` | `Nullable(String)` | Employee GUID used to link records across feeds. |
| `Medewerkernummer` | `Nullable(String)` | AFAS employee number, distinct from the GUID. |
| `Werkgever_ID` | `Nullable(String)` | Employer code. |
| `Medewerkersoort_Code` | `Nullable(String)` | Employee category code. |
| `Medewerkersoort` | `Nullable(String)` | Employee category description. |
| `Datum_In_Dienst` | `Nullable(Date32)` | Recorded employment start date. |
| `Datum_Uit_Dienst` | `Nullable(Date32)` | Recorded employment end date, if known. |

### Dim_Organisatie

One row per effective version of an organisational unit. [View SQL](../sql/dimensions/Dim_Organisatie.sql)

**Key** — Organisatieversie_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Organisatieversie_ID` | `Nullable(String)` | Organisational unit code combined with the effective start date. |
| `Organisatie_ID` | `Nullable(String)` | Unit code shared across versions of the same unit. |
| `Organisatie_Naam` | `Nullable(String)` | Name of the organisational unit. |
| `Bovenliggende_Organisatie_ID` | `Nullable(String)` | Parent unit code, if present. |
| `Leidinggevende_GUID` | `Nullable(String)` | Manager identifier from the organisational structure. |
| `Geldig_Vanaf` | `Nullable(Date32)` | First date this version applies. |
| `Geldig_Tot_En_Met` | `Nullable(Date32)` | Last date this version applies, inclusive. |
| `IsActueel` | `Nullable(UInt8)` | Version is valid on the evaluation date. |

### Dim_VerzuimCategorie

One row per absence duration band (1–7, 8–42, 43–365 or 366+ days). [View SQL](../sql/dimensions/Dim_VerzuimCategorie.sql)

**Key** — VerzuimCategorieID.

| Column Name | Data Type | Description |
|---|---|---|
| `VerzuimCategorieID` | `UInt8` | Absence duration band key. |
| `VerzuimCategorie` | `String` | Dutch label for the duration band. |
| `MinDagen` | `UInt32` | Inclusive lower bound in calendar days. |
| `MaxDagen` | `Nullable(UInt32)` | Inclusive upper bound in days. NULL indicates no upper limit. |

### Dim_Verzuimsoort

One row per absence type. [View SQL](../sql/dimensions/Dim_Verzuimsoort.sql)

**Key** — Verzuimsoort_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Verzuimsoort_ID` | `String` | Absence type used as a key. Missing types map to UNKNOWN. |
| `Verzuimsoort` | `String` | Absence type label. Missing values map to Onbekend. |

### Dim_Werkgever

One row per employer. [View SQL](../sql/dimensions/Dim_Werkgever.sql)

**Key** — Werkgever_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Werkgever_ID` | `Nullable(String)` | Employer code. |
| `Werkgever_Naam` | `Nullable(String)` | Employer name from AFAS. |

## Facts

### Fact_Contracten

One row per contract period per employee and appointment. [View SQL](../sql/facts/Fact_Contracten.sql)

**Key** — Medewerker_ID, Dienstverband_ID, Begindatum_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Medewerker_ID` | `Nullable(String)` | Employee GUID used to link records across feeds. |
| `Dienstverband_ID` | `Nullable(String)` | Appointment identifier within an employee. |
| `Begindatum_ID` | `Nullable(UInt32)` | Start date key in YYYYMMDD format. |
| `Einddatum_ID` | `Nullable(UInt32)` | End date key in YYYYMMDD format, if known. |
| `Begindatum` | `Nullable(Date32)` | First day of the period. |
| `Einddatum` | `Nullable(Date32)` | Last day of the period, if known. |
| `IsActief` | `Nullable(UInt8)` | Period includes the evaluation date in Amsterdam. |
| `Werkgever_ID` | `Nullable(String)` | Employer code. |
| `Contracttype_ID` | `String` | Contract type code. Missing codes map to UNKNOWN. |
| `Contractduur_Dagen` | `Nullable(Int64)` | Calendar days between contract dates, including both endpoints. |
| `Aantal_Contracten` | `UInt8` | One per contract period. |

### Fact_Functiehistorie

One row per job period per employee and appointment. [View SQL](../sql/facts/Fact_Functiehistorie.sql)

**Key** — Medewerker_ID, Dienstverband_ID, Begindatum_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Medewerker_ID` | `Nullable(String)` | Employee GUID used to link records across feeds. |
| `Dienstverband_ID` | `Nullable(String)` | Appointment identifier within an employee. |
| `Begindatum_ID` | `Nullable(UInt32)` | Start date key in YYYYMMDD format. |
| `Einddatum_ID` | `Nullable(UInt32)` | End date key in YYYYMMDD format, if known. |
| `Begindatum` | `Nullable(Date32)` | First day of the period. |
| `Einddatum` | `Nullable(Date32)` | Last day of the period, if known. |
| `IsActief` | `Nullable(UInt8)` | Period includes the evaluation date in Amsterdam. |
| `Functie_ID` | `Nullable(String)` | AFAS job code. |
| `Organisatie_ID` | `Nullable(String)` | Unit code shared across versions of the same unit. |
| `Functieduur_Dagen` | `Nullable(Int64)` | Calendar days in the role, including both endpoints. |

### Fact_In_Door_Uitstroom

One row per movement type per employee, date and applicable appointment. [View SQL](../sql/facts/Fact_In_Door_Uitstroom.sql)

**Key** — Datum_ID, Medewerker_ID, Mutatiesoort, Dienstverband_ID.

Entries and exits have no appointment ID. The key treats a missing appointment as an empty string.

| Column Name | Data Type | Description |
|---|---|---|
| `Datum_ID` | `Nullable(UInt32)` | Calendar key in YYYYMMDD format. |
| `Mutatiedatum` | `Nullable(Date32)` | Effective date of the movement. |
| `Medewerker_ID` | `Nullable(String)` | Employee GUID used to link records across feeds. |
| `Dienstverband_ID` | `Nullable(String)` | Appointment identifier within an employee. |
| `Mutatiesoort` | `String` | Entry (Instroom), transfer (Doorstroom) or exit (Uitstroom). |
| `IsGepland` | `Nullable(UInt8)` | Event occurs after the evaluation date. |
| `Vorige_Functie_ID` | `Nullable(String)` | Previous job code for a transfer. |
| `Functie_ID` | `Nullable(String)` | AFAS job code. |
| `Vorige_Organisatie_ID` | `Nullable(String)` | Previous unit code for a transfer. |
| `Organisatie_ID` | `Nullable(String)` | Unit code shared across versions of the same unit. |
| `Aantal_Mutaties` | `UInt8` | One per movement event. |
| `Netto_Mutatie` | `Int16` | Entry contributes +1, exit −1 and transfer 0. |

### Fact_Personeelsbestand

One row per appointment per employee on a reference date. [View SQL](../sql/facts/Fact_Personeelsbestand.sql)

**Key** — Datum_ID, Medewerker_ID, Dienstverband_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Datum_ID` | `UInt32` | Calendar key in YYYYMMDD format. |
| `Peildatum` | `Date` | Workforce reference date, either month end or the evaluation date. |
| `IsMaandEinde` | `UInt8` | Date falls on the last day of a month. |
| `Medewerker_ID` | `Nullable(String)` | Employee GUID used to link records across feeds. |
| `Dienstverband_ID` | `Nullable(String)` | Appointment identifier within an employee. |
| `Werkgever_ID` | `Nullable(String)` | Employer code. |
| `Contracttype_ID` | `String` | Contract type code. Missing codes map to UNKNOWN. |
| `Functie_ID` | `Nullable(String)` | AFAS job code. |
| `Organisatie_ID` | `Nullable(String)` | Unit code shared across versions of the same unit. |
| `Organisatieversie_ID` | `Nullable(String)` | Organisational unit code combined with the effective start date. |
| `Aantal_FTE` | `Nullable(Float64)` | Full-time equivalent for the appointment. A missing value is not zero. |
| `Uren_Per_Week` | `Nullable(Float64)` | Scheduled hours per week. |
| `Dienstmaanden` | `Nullable(Int64)` | Completed months since employment began. |
| `Dienstjaren` | `Nullable(Int64)` | Completed years since employment began. |
| `UitDienstBinnen90Dagen` | `Nullable(UInt8)` | Recorded employment ends 1 to 90 days after the reference date. NULL if unknown. |
| `OnvolledigeToewijzing` | `UInt8` | FTE, job code or organisational version is missing. |

### Fact_Rooster

One row per roster period per employee and appointment. [View SQL](../sql/facts/Fact_Rooster.sql)

**Key** — Medewerker_ID, Dienstverband_ID, Begindatum_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Medewerker_ID` | `Nullable(String)` | Employee GUID used to link records across feeds. |
| `Dienstverband_ID` | `Nullable(String)` | Appointment identifier within an employee. |
| `Begindatum_ID` | `Nullable(UInt32)` | Start date key in YYYYMMDD format. |
| `Einddatum_ID` | `Nullable(UInt32)` | End date key in YYYYMMDD format, if known. |
| `Begindatum` | `Nullable(Date32)` | First day of the period. |
| `Einddatum` | `Nullable(Date32)` | Last day of the period, if known. |
| `IsActief` | `Nullable(UInt8)` | Period includes the evaluation date in Amsterdam. |
| `Aantal_FTE` | `Nullable(Float64)` | Full-time equivalent for the appointment. A missing value is not zero. |
| `Uren_Per_Week` | `Nullable(Float64)` | Scheduled hours per week. |
| `Parttime_Percentage` | `Nullable(Float64)` | Part-time percentage reported by AFAS. |

### Fact_Verzuim

One row per absence notification per employee and appointment. [View SQL](../sql/facts/Fact_Verzuim.sql)

**Key** — Medewerker_ID, Dienstverband_ID, Verzuimmelding_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Medewerker_ID` | `Nullable(String)` | Employee GUID used to link records across feeds. |
| `Dienstverband_ID` | `Nullable(String)` | Appointment identifier within an employee. |
| `Verzuimmelding_ID` | `Nullable(String)` | Identifier of the original absence notification. |
| `Verzuimsoort_ID` | `String` | Absence type used as a key. Missing types map to UNKNOWN. |
| `Begindatum_ID` | `Nullable(UInt32)` | Start date key in YYYYMMDD format. |
| `Einddatum_ID` | `Nullable(UInt32)` | End date key in YYYYMMDD format, if known. |
| `Begindatum` | `Nullable(Date)` | First day of the period. |
| `Einddatum` | `Nullable(Date)` | Last day of the period, if known. |
| `Verzuimdagen_Tot_Peildatum` | `Nullable(Int64)` | Inclusive calendar days through the earlier of the end date and evaluation date, floored at zero. |
| `VerzuimCategorieID` | `Nullable(UInt8)` | Absence duration band key. |
| `IsActief` | `Nullable(UInt8)` | Period includes the evaluation date in Amsterdam. |
| `Medewerker_Bekend` | `Nullable(UInt8)` | Employee key exists in Dim_Medewerker. |
| `Aantal_Bronregels` | `UInt64` | Number of progression rows combined into this case. |
| `Aantal_Meldingen` | `UInt8` | One per grouped absence notification. |

## Raw tables

Each table below belongs to `wijzer_raw`. The [loader](../src/ingestion.py) adds the same two metadata fields to each delivery. Source fields remain text until staging.

### Shared batch fields

| Column Name | Data Type | Description |
|---|---|---|
| `batch_id` | `String` | UUID assigned to this delivery. |
| `loaded_at` | `DateTime64(3, 'UTC')` | UTC ingestion timestamp with millisecond precision. |

### afas_medewerker_actueel

| Column Name | Data Type | Description |
|---|---|---|
| `Datum_in_dienst` | `Nullable(String)` | Employment start date. |
| `Datum_uit_dienst` | `Nullable(String)` | Employment end date. |
| `GUID` | `Nullable(String)` | Employee GUID. |
| `Medewerker` | `Nullable(String)` | Employee number. |
| `Naam_werkgever` | `Nullable(String)` | Employer name. |
| `Soort_medewerker` | `Nullable(String)` | Employee category label. |
| `Soort_medewerker_code` | `Nullable(String)` | Employee category code. |
| `Werkgever` | `Nullable(String)` | Employer code. |

### afas_medewerker_contracten

| Column Name | Data Type | Description |
|---|---|---|
| `GUID` | `Nullable(String)` | Employee GUID. |
| `Dienstverband` | `Nullable(String)` | Appointment identifier. |
| `Begindatum_contract` | `Nullable(String)` | Start date of the contract. |
| `Einddatum_contract` | `Nullable(String)` | End date of the contract. |
| `Type_contract_code` | `Nullable(String)` | Contract type code. |
| `Type_contract` | `Nullable(String)` | Contract type description. |
| `Werkgever` | `Nullable(String)` | Employer code. |
| `Naam_werkgever` | `Nullable(String)` | Employer name. |

### afas_medewerker_functie

| Column Name | Data Type | Description |
|---|---|---|
| `Begindatum_functie` | `Nullable(String)` | Start date of the job assignment. |
| `Dienstverband` | `Nullable(String)` | Appointment identifier. |
| `Einddatum_functie` | `Nullable(String)` | End date of the job assignment. |
| `Functie` | `Nullable(String)` | Job code. |
| `GUID` | `Nullable(String)` | Employee GUID. |
| `Omschrijving` | `Nullable(String)` | Job title supplied by AFAS. |
| `Organisatorische_eenheid` | `Nullable(String)` | Organisational unit code. |

### afas_organigram_details

| Column Name | Data Type | Description |
|---|---|---|
| `Org._eenheid` | `Nullable(String)` | Organisational unit code. |
| `Omschrijving_OE` | `Nullable(String)` | Organisational unit name. |
| `Bovenliggende_org._eenheid` | `Nullable(String)` | Parent unit code. |
| `GUID_Leidinggev.` | `Nullable(String)` | Manager GUID. |
| `Begindatum_organigram` | `Nullable(String)` | Start date of the organisational version. |
| `Einddatum_organigram` | `Nullable(String)` | End date of the organisational version. |

### afas_medewerker_rooster

| Column Name | Data Type | Description |
|---|---|---|
| `Aantal_FTE` | `Nullable(String)` | Appointment FTE before numeric conversion. |
| `Aantal_uren_per_week` | `Nullable(String)` | Scheduled weekly hours. |
| `Begindatum_rooster` | `Nullable(String)` | Start date of the roster. |
| `Dienstverband` | `Nullable(String)` | Appointment identifier. |
| `Einddatum_rooster` | `Nullable(String)` | End date of the roster. |
| `GUID` | `Nullable(String)` | Employee GUID. |
| `Parttime____` | `Nullable(String)` | Part-time percentage before conversion. |

### afas_medewerker_verzuimverloop

| Column Name | Data Type | Description |
|---|---|---|
| `Begindatum_-tijd` | `Nullable(String)` | Start date and time of an absence progression record. |
| `Dienstverband` | `Nullable(String)` | Appointment identifier. |
| `EindDatum` | `Nullable(String)` | Absence end date used in case aggregation. |
| `Einddatum_-tijd` | `Nullable(String)` | End date and time of an absence progression record. |
| `Gewijzigd_op` | `Nullable(String)` | Last modification date. |
| `Medewerker_GUID` | `Nullable(String)` | Employee GUID on an absence record. |
| `Percentage_aanwezig` | `Nullable(String)` | Recorded attendance percentage. |
| `Verzuimmelding` | `Nullable(String)` | Absence notification identifier. |
| `Verzuimsoort` | `Nullable(String)` | Absence type as supplied by AFAS. |
