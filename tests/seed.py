"""Seed a disposable empty Compose warehouse without accessing AFAS."""
import os
from urllib.parse import urlparse

import clickhouse_connect
from ingestion import SOURCES, load


def fixture():
    values = dict(GUID="TEST-1", Medewerker="TEST-1", Medewerker_GUID="TEST-1",
                  Werkgever="TEST", Naam_werkgever="Synthetic", Dienstverband="1",
                  Soort_medewerker="Synthetic", Soort_medewerker_code="S",
                  Datum_in_dienst="2024-01-01", Functie="F1", Omschrijving="Synthetic",
                  Organisatorische_eenheid="O1", Aantal_FTE="1", Aantal_uren_per_week="40",
                  Parttime____="100", Type_contract_code="X", Type_contract="Synthetic",
                  Verzuimmelding="CASE-1", Verzuimsoort="Synthetic", EindDatum="2024-02-02",
                  Gewijzigd_op="2024-02-02", Omschrijving_OE="Synthetic")
    values.update({"Org._eenheid": "O1", "Begindatum_-tijd": "2024-02-01",
                   "Einddatum_-tijd": "2024-02-02"})
    for key, spec in SOURCES.items():
        yield key, {k: values.get(k, "2024-01-01" if k.startswith("Begindatum") else None)
                    for k in spec["columns"]}


if __name__ == "__main__":
    url = urlparse(os.environ["AIRFLOW_CONN_WIJZER_CLICKHOUSE"])
    if url.hostname != "clickhouse":
        raise RuntimeError("Only use the isolated Compose service")
    with clickhouse_connect.get_client(host=url.hostname, port=url.port, username=url.username,
                                      password=url.password) as client:
        if client.query("SELECT count() FROM system.tables WHERE database IN "
                        "('wijzer_raw','wijzer_staging','wijzer_reporting')").result_rows[0][0]:
            raise RuntimeError("Requires empty databases")
        for source, row in fixture():
            load(client, source, [row])
