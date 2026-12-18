"""Read-only validation for the Wijzer staging views."""


def validate(client, view, key):
    query = f"""
        SELECT
            count() AS records
          , uniqExact({key}) AS unique_ids
          , countIf(empty(trimBoth(ifNull(toString({key}), '')))) AS missing_ids
        FROM wijzer_staging.{view}
    """
    total, unique, missing = client.query(query).result_rows[0]
    print(f"{view}: rows={total}, unique={unique}, missing={missing}")
    if not total or unique != total or missing:
        raise ValueError(f"{view}: expected one row per non-empty {key}")


KEYS = {
    "Dim_Datum": "Datum_ID",
    "Dim_Functie": "Functie_ID",
    "Dim_Werkgever": "Werkgever_ID",
    "Dim_Medewerker": "Medewerker_ID",
    "Dim_Contract": "Contracttype_ID",
    "Dim_Verzuimsoort": "Verzuimsoort_ID",
    "Dim_Organisatie": "Organisatieversie_ID",
    "Dim_VerzuimCategorie": "VerzuimCategorieID",
}


def check_categories(rows):
    expected = [(1, "Kort verzuim", 1, 7), (2, "Middellang verzuim", 8, 42),
                (3, "Lang verzuim", 43, 365), (4, "Extra lang verzuim", 366, None)]
    if list(map(tuple, rows)) != expected:
        raise ValueError("Unexpected absence categories or limits")
    for day, expected_ids in [(0, []), (1, [1]), (7, [1]), (8, [2]), (42, [2]),
                              (43, [3]), (365, [3]), (366, [4]), (100000, [4])]:
        ids = [i for i, _, lo, hi in rows if lo <= day and (hi is None or day <= hi)]
        if ids != expected_ids:
            raise ValueError(f"Incorrect category at day {day}")
    print("DQ categories: 9 boundary checks passed")


def validate_all(client):
    errors = []
    for view, key in KEYS.items():
        try:
            validate(client, view, key)
        except ValueError as exc:
            errors.append(str(exc))
    check_categories(client.query("""
        SELECT VerzuimCategorieID
          , VerzuimCategorie
          , MinDagen
          , MaxDagen
        FROM wijzer_staging.Dim_VerzuimCategorie
        ORDER BY VerzuimCategorieID
    """).result_rows)
    checks = {
        "employee dates": "FROM Dim_Medewerker WHERE isNull(Datum_In_Dienst) OR Datum_In_Dienst > Datum_Uit_Dienst",
        "employer links": "FROM Dim_Medewerker WHERE isNull(Werkgever_ID) OR Werkgever_ID NOT IN (SELECT Werkgever_ID FROM Dim_Werkgever)",
        "organisation dates": "FROM Dim_Organisatie WHERE isNull(Geldig_Vanaf) OR Geldig_Vanaf > Geldig_Tot_En_Met",
        "calendar keys": "FROM Dim_Datum WHERE Datum_ID != toYYYYMMDD(Datum)",
        "missing contract types": "FROM Dim_Contract WHERE Contracttype_ID = 'UNKNOWN'",
    }
    for label, clause in checks.items():
        bad = client.query("SELECT count() " + clause).result_rows[0][0]
        print(f"DQ {label}: {bad} errors")
        if bad:
            errors.append(label)
    rows, ids = client.query("""
        SELECT count()
          , uniqExact(trimBoth(Medewerker_GUID))
        FROM afas_medewerker_verzuimverloop
        WHERE isNull(Medewerker_GUID) OR trimBoth(Medewerker_GUID) NOT IN
            (SELECT Medewerker_ID FROM Dim_Medewerker)
    """).result_rows[0]
    print(f"DQ {'WARNING' if rows else 'OK'} unmatched absence rows={rows}, IDs={ids}")
    if errors:
        raise ValueError(" | ".join(errors))
