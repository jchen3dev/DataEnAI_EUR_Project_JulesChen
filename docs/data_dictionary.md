# Data Dictionary

The tables use the Dutch column names from ClickHouse. Expand a table to see its fields. `Nullable` means the value can be missing. Flags use 1 for yes and 0 for no.

## Dimensions

<details>
<summary><strong>Dim_Contract</strong></summary>

One row per contract type.

**Key** — Contracttype_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Contracttype_ID` | `String` | Contract type code. Missing codes map to UNKNOWN. |
| `Contracttype` | `String` | Contract type label. Missing labels map to Onbekend. |

</details>

<details>
<summary><strong>Dim_Datum</strong></summary>

One row per calendar day from 1990 through 2050.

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

</details>

<details>
<summary><strong>Dim_Functie</strong></summary>

One row per job code.

**Key** — Functie_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Functie_ID` | `Nullable(String)` | AFAS job code. |
| `Omschrijving` | `Nullable(String)` | Job title supplied by AFAS. |
| `functiegroep` | `String` | Reporting group assigned from the job title. Unmapped titles use Overig. |

</details>

<details>
<summary><strong>Dim_Medewerker</strong></summary>

One row per employee.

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

</details>

<details>
<summary><strong>Dim_Organisatie</strong></summary>

One row per effective version of an organisational unit.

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

</details>

<details>
<summary><strong>Dim_VerzuimCategorie</strong></summary>

One row per absence duration band (1–7, 8–42, 43–365 or 366+ days).

**Key** — VerzuimCategorieID.

| Column Name | Data Type | Description |
|---|---|---|
| `VerzuimCategorieID` | `UInt8` | Absence duration band key. |
| `VerzuimCategorie` | `String` | Dutch label for the duration band. |
| `MinDagen` | `UInt32` | Inclusive lower bound in calendar days. |
| `MaxDagen` | `Nullable(UInt32)` | Inclusive upper bound in days. NULL indicates no upper limit. |

</details>

<details>
<summary><strong>Dim_Verzuimsoort</strong></summary>

One row per absence type.

**Key** — Verzuimsoort_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Verzuimsoort_ID` | `String` | Absence type used as a key. Missing types map to UNKNOWN. |
| `Verzuimsoort` | `String` | Absence type label. Missing values map to Onbekend. |

</details>

<details>
<summary><strong>Dim_Werkgever</strong></summary>

One row per employer.

**Key** — Werkgever_ID.

| Column Name | Data Type | Description |
|---|---|---|
| `Werkgever_ID` | `Nullable(String)` | Employer code. |
| `Werkgever_Naam` | `Nullable(String)` | Employer name from AFAS. |

</details>

## Facts

For headcount, count each employee once. For FTE, add the appointment values for one date only when all values are available.

<details>
<summary><strong>Fact_Contracten</strong></summary>

One row per contract period per employee and appointment.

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

</details>

<details>
<summary><strong>Fact_Functiehistorie</strong></summary>

One row per job period per employee and appointment.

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

</details>

<details>
<summary><strong>Fact_In_Door_Uitstroom</strong></summary>

One row per movement type per employee, date and applicable appointment.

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

</details>

<details>
<summary><strong>Fact_Personeelsbestand</strong></summary>

One row per appointment per employee on a reference date.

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

</details>

<details>
<summary><strong>Fact_Rooster</strong></summary>

One row per roster period per employee and appointment.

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

</details>

<details>
<summary><strong>Fact_Verzuim</strong></summary>

One row per absence notification per employee and appointment.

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

</details>

## Raw tables

Raw fields arrive as text. Every batch includes an ID and a timestamp.

<details>
<summary><strong>Shared batch fields</strong></summary>

| Column Name | Data Type | Description |
|---|---|---|
| `batch_id` | `String` | UUID assigned to this delivery. |
| `loaded_at` | `DateTime64(3, 'UTC')` | UTC ingestion timestamp with millisecond precision. |

</details>

<details>
<summary><strong>afas_medewerker_actueel</strong></summary>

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

</details>

<details>
<summary><strong>afas_medewerker_contracten</strong></summary>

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

</details>

<details>
<summary><strong>afas_medewerker_functie</strong></summary>

| Column Name | Data Type | Description |
|---|---|---|
| `Begindatum_functie` | `Nullable(String)` | Start date of the job assignment. |
| `Dienstverband` | `Nullable(String)` | Appointment identifier. |
| `Einddatum_functie` | `Nullable(String)` | End date of the job assignment. |
| `Functie` | `Nullable(String)` | Job code. |
| `GUID` | `Nullable(String)` | Employee GUID. |
| `Omschrijving` | `Nullable(String)` | Job title supplied by AFAS. |
| `Organisatorische_eenheid` | `Nullable(String)` | Organisational unit code. |

</details>

<details>
<summary><strong>afas_organigram_details</strong></summary>

| Column Name | Data Type | Description |
|---|---|---|
| `Org._eenheid` | `Nullable(String)` | Organisational unit code. |
| `Omschrijving_OE` | `Nullable(String)` | Organisational unit name. |
| `Bovenliggende_org._eenheid` | `Nullable(String)` | Parent unit code. |
| `GUID_Leidinggev.` | `Nullable(String)` | Manager GUID. |
| `Begindatum_organigram` | `Nullable(String)` | Start date of the organisational version. |
| `Einddatum_organigram` | `Nullable(String)` | End date of the organisational version. |

</details>

<details>
<summary><strong>afas_medewerker_rooster</strong></summary>

| Column Name | Data Type | Description |
|---|---|---|
| `Aantal_FTE` | `Nullable(String)` | Appointment FTE before numeric conversion. |
| `Aantal_uren_per_week` | `Nullable(String)` | Scheduled weekly hours. |
| `Begindatum_rooster` | `Nullable(String)` | Start date of the roster. |
| `Dienstverband` | `Nullable(String)` | Appointment identifier. |
| `Einddatum_rooster` | `Nullable(String)` | End date of the roster. |
| `GUID` | `Nullable(String)` | Employee GUID. |
| `Parttime____` | `Nullable(String)` | Part-time percentage before conversion. |

</details>

<details>
<summary><strong>afas_medewerker_verzuimverloop</strong></summary>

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

</details>
