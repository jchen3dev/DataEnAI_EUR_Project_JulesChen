"""Aggregate validation and lossless publishing. No HR values in logs."""
from contextlib import contextmanager


@contextmanager
def connection():
    import clickhouse_connect
    from airflow.sdk import BaseHook
    conn = BaseHook.get_connection("wijzer_clickhouse")
    client = clickhouse_connect.get_client(
        host=conn.host or "clickhouse-server", port=conn.port or 8123,
        username=conn.login, password=conn.password, database="wijzer_staging")
    try:
        yield client
    finally:
        client.close()


def validate_facts(c):
    def check(name, query):
        n, unique, errors = c.query(query).result_rows[0]
        print(f"FACT {name}: rows={n} unique={unique} errors={errors}")
        if not n or unique != n or errors:
            raise ValueError(f"{name} failed grain or business checks")

    for name, extra in {
        "Contracten": "Contracttype_ID NOT IN (SELECT Contracttype_ID FROM Dim_Contract)",
        "Rooster": "isNull(Aantal_FTE) OR Aantal_FTE < 0 OR Uren_Per_Week < 0",
        "Functiehistorie": "isNull(Functie_ID) OR Functie_ID NOT IN (SELECT Functie_ID FROM Dim_Functie)",
    }.items():
        check(name, f"""
            SELECT count()
              , uniqExact(tuple(Medewerker_ID, Dienstverband_ID, Begindatum))
              , countIf(isNull(Begindatum) OR empty(ifNull(Dienstverband_ID,''))
                    OR empty(ifNull(Medewerker_ID,'')) OR Einddatum < Begindatum
                    OR Medewerker_ID NOT IN (SELECT Medewerker_ID FROM Dim_Medewerker)
                    OR {extra})
            FROM Fact_{name}
        """)
    check("Verzuim", """
        SELECT count()
          , uniqExact(tuple(Medewerker_ID, Dienstverband_ID, Verzuimmelding_ID))
          , countIf(isNull(Verzuimmelding_ID) OR isNull(Begindatum) OR Einddatum < Begindatum
                OR (Verzuimdagen_Tot_Peildatum > 0 AND isNull(VerzuimCategorieID)))
            + (sum(Aantal_Bronregels) != (SELECT count() FROM afas_medewerker_verzuimverloop))
        FROM Fact_Verzuim
    """)
    check("Personeelsbestand", """
        SELECT count()
          , uniqExact(tuple(Medewerker_ID, Dienstverband_ID, Peildatum))
          , countIf(isNull(Peildatum) OR (Peildatum = toDate(now('Europe/Amsterdam')) AND OnvolledigeToewijzing))
        FROM Fact_Personeelsbestand
    """)
    gaps, fte, roster = c.query("""
        SELECT countIf(OnvolledigeToewijzing)
          , sumIf(Aantal_FTE, Peildatum = toDate(now('Europe/Amsterdam')))
          , (SELECT sumIf(Aantal_FTE, IsActief) FROM Fact_Rooster)
        FROM Fact_Personeelsbestand
    """).result_rows[0]
    if gaps:
        print(f"DQ WARNING incomplete historical allocations={gaps}")
    if abs(fte - roster) > 0.00001:
        raise ValueError("Current FTE does not reconcile")
    check("In_Door_Uitstroom", """
        SELECT count()
          , uniqExact(tuple(Medewerker_ID, Dienstverband_ID, Mutatiedatum, Mutatiesoort))
          , countIf(isNull(Mutatiedatum) OR Mutatiesoort NOT IN ('Instroom','Doorstroom','Uitstroom'))
            + (countIf(Mutatiesoort='Instroom') != (SELECT count(Datum_In_Dienst) FROM Dim_Medewerker))
            + (countIf(Mutatiesoort='Uitstroom') != (SELECT count(Datum_Uit_Dienst) FROM Dim_Medewerker))
        FROM Fact_In_Door_Uitstroom
    """)


def fingerprint(client, table):
    return client.query(f"""
        SELECT count()
          , sum(cityHash64(tuple(*)))
          , groupBitXor(sipHash64(tuple(*)))
        FROM {table}
    """).result_rows[0]


def prepare(client, table):
    from wijzer_keys import engine
    # Match the live physical layout during the one-time migration.
    meta = client.query("""
        SELECT sorting_key, primary_key
        FROM system.tables
        WHERE database='wijzer_reporting' AND name={name:String}
    """, parameters={"name": table}).result_rows
    layout = engine(table)
    if meta and meta[0] == ("", ""):
        layout = "ENGINE = MergeTree ORDER BY tuple()"
    elif meta:
        from wijzer_keys import PK
        fields = ", ".join(PK[table])
        # ClickHouse may retain parentheses on a single-column index.
        accepted = {fields}
        if len(PK[table]) == 1:
            accepted.add(f"({fields})")
        if any(value not in accepted for value in meta[0]):
            raise ValueError(f"Unexpected reporting index for {table}: {meta[0]}")
    source = f"wijzer_staging.{table}"
    tmp = f"wijzer_staging.__publish_{table}"
    client.command(f"""
        CREATE OR REPLACE TABLE {tmp}
        {layout}
        AS SELECT * FROM {source}
    """)
    verify(client, source, tmp)


def verify(client, source, target):
    expected = fingerprint(client, source)
    if not expected[0] or expected != fingerprint(client, target):
        raise ValueError(f"{target}: count or checksum mismatch")
    print(f"REPORT verified {target}: {expected[0]} rows")


def publish_all(client, tables):
    from wijzer_keys import PK, engine, validate_keys
    if set(tables) != set(PK):
        raise ValueError("Incomplete publication manifest")
    validate_keys(client, "wijzer_staging.__publish_")
    blocked = []
    for table in tables:
        tmp = f"wijzer_staging.__publish_{table}"
        target = f"wijzer_reporting.{table}"
        verify(client, f"wijzer_staging.{table}", tmp)
        if int(client.command(f"EXISTS TABLE {target}")):
            if fingerprint(client, target) != fingerprint(client, tmp):
                if not int(client.command(f"CHECK GRANT ALTER DELETE ON {target}")):
                    blocked.append(table)
    if blocked:
        raise PermissionError(f"Before publication grant ALTER DELETE on changed reporting tables: {blocked}")
    for table in tables:
        tmp = f"wijzer_staging.__publish_{table}"
        target = f"wijzer_reporting.{table}"
        if not int(client.command(f"EXISTS TABLE {target}")):
            client.command(f"CREATE TABLE {target} {engine(table)} AS SELECT * FROM {tmp}")
        elif fingerprint(client, target) != fingerprint(client, tmp):
            client.command(f"ALTER TABLE {target} REPLACE PARTITION tuple() FROM {tmp}")
        verify(client, tmp, target)
    validate_keys(client, "wijzer_reporting.")
    for table in tables:
        client.command(f"DROP TABLE IF EXISTS wijzer_staging.__publish_{table}")
