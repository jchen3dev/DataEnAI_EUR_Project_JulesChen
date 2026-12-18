"""Reporting keys. Identifiers come only from the fixed warehouse specification."""
from wijzer_quality import KEYS

PERIOD = ("Medewerker_ID", "Dienstverband_ID", "Begindatum_ID")
PK = {name: (key,) for name, key in KEYS.items()}
PK.update({
    "Fact_Contracten": PERIOD,
    "Fact_Rooster": PERIOD,
    "Fact_Functiehistorie": PERIOD,
    "Fact_Verzuim": ("Medewerker_ID", "Dienstverband_ID", "Verzuimmelding_ID"),
    "Fact_Personeelsbestand": ("Datum_ID", "Medewerker_ID", "Dienstverband_ID"),
    "Fact_In_Door_Uitstroom": ("Datum_ID", "Medewerker_ID", "Mutatiesoort",
                               "ifNull(Dienstverband_ID, '')"),
})

# child, child column, parent
FK = [("Dim_Medewerker", "Werkgever_ID", "Dim_Werkgever")]
FK += [
    ('Fact_Contracten', 'Begindatum_ID', 'Dim_Datum'),
    ('Fact_Contracten', 'Einddatum_ID', 'Dim_Datum'),
    ('Fact_Contracten', 'Werkgever_ID', 'Dim_Werkgever'),
    ('Fact_Contracten', 'Medewerker_ID', 'Dim_Medewerker'),
    ('Fact_Contracten', 'Contracttype_ID', 'Dim_Contract'),
    ('Fact_Functiehistorie', 'Begindatum_ID', 'Dim_Datum'),
    ('Fact_Functiehistorie', 'Einddatum_ID', 'Dim_Datum'),
    ('Fact_Functiehistorie', 'Functie_ID', 'Dim_Functie'),
    ('Fact_Functiehistorie', 'Medewerker_ID', 'Dim_Medewerker'),
    ('Fact_In_Door_Uitstroom', 'Datum_ID', 'Dim_Datum'),
    ('Fact_In_Door_Uitstroom', 'Vorige_Functie_ID', 'Dim_Functie'),
    ('Fact_In_Door_Uitstroom', 'Functie_ID', 'Dim_Functie'),
    ('Fact_In_Door_Uitstroom', 'Medewerker_ID', 'Dim_Medewerker'),
    ('Fact_Personeelsbestand', 'Datum_ID', 'Dim_Datum'),
    ('Fact_Personeelsbestand', 'Functie_ID', 'Dim_Functie'),
    ('Fact_Personeelsbestand', 'Werkgever_ID', 'Dim_Werkgever'),
    ('Fact_Personeelsbestand', 'Medewerker_ID', 'Dim_Medewerker'),
    ('Fact_Personeelsbestand', 'Contracttype_ID', 'Dim_Contract'),
    ('Fact_Personeelsbestand', 'Organisatieversie_ID', 'Dim_Organisatie'),
    ('Fact_Rooster', 'Begindatum_ID', 'Dim_Datum'),
    ('Fact_Rooster', 'Einddatum_ID', 'Dim_Datum'),
    ('Fact_Rooster', 'Medewerker_ID', 'Dim_Medewerker'),
    ('Fact_Verzuim', 'Begindatum_ID', 'Dim_Datum'),
    ('Fact_Verzuim', 'Einddatum_ID', 'Dim_Datum'),
    ('Fact_Verzuim', 'Medewerker_ID', 'Dim_Medewerker'),
    ('Fact_Verzuim', 'Verzuimsoort_ID', 'Dim_Verzuimsoort'),
    ('Fact_Verzuim', 'VerzuimCategorieID', 'Dim_VerzuimCategorie'),
]

def engine(name):
    fields = ", ".join(PK[name])
    return (f"ENGINE = MergeTree PRIMARY KEY ({fields}) ORDER BY ({fields}) "
            "SETTINGS allow_nullable_key = 1")


def pk_sql(prefix, table):
    cols = PK[table]
    missing = " OR ".join(f"empty(trimBoth(ifNull(toString({x}), '')))"
                           for x in cols if not x.startswith("ifNull("))
    if table == "Fact_In_Door_Uitstroom":
        missing += " OR (Mutatiesoort='Doorstroom' AND empty(trimBoth(ifNull(Dienstverband_ID,''))))"
    return f"""SELECT count() AS records
  , uniqExact(tuple({', '.join(cols)})) AS distinct_keys
  , countIf({missing}) AS missing_keys
FROM {prefix}{table}"""


def fk_sql(prefix, t, col, parent):
    return f"""SELECT countIf(isNull({col})) AS null_rows
  , countIf(isNotNull({col}) AND {col} NOT IN
        (SELECT {KEYS[parent]} FROM {prefix}{parent})) AS orphan_rows
FROM {prefix}{t}"""


def optional(t, col):
    return (col == "Einddatum_ID" or
            (t == "Fact_Verzuim" and col == "VerzuimCategorieID") or
            (t == "Fact_Personeelsbestand" and col in ("Functie_ID", "Organisatieversie_ID")) or
            (t == "Fact_In_Door_Uitstroom" and col in ("Functie_ID", "Vorige_Functie_ID")))


def validate_keys(c, prefix):
    failures = []
    for t in PK:
        rows, distinct, missing = c.query(pk_sql(prefix, t)).result_rows[0]
        print(f"KEY PK {prefix}{t} {rows} {distinct} {missing}")
        if not rows or rows != distinct or missing:
            failures.append(t)
    for t, col, parent in FK:
        nulls, orphans = c.query(fk_sql(prefix, t, col, parent)).result_rows[0]
        warning = t == "Fact_Verzuim" and col == "Medewerker_ID"
        print(f"KEY FK {prefix}{t}.{col} {nulls} {orphans}")
        if nulls and not optional(t, col):
            failures.append(t + "." + col)
        if orphans and warning:
            print(f"DQ WARNING unmatched absence cases={orphans}")
        elif orphans:
            failures.append(t + "." + col)
    if failures:
        raise ValueError(f"Key checks failed: {failures}")
