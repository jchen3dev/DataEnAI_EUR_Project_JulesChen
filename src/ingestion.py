"""Full AFAS snapshots. Keep source records inside the worker."""
import json
import re
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT / "config/sources.json").read_text())


def fetch(tenant, connector, login, secret):
    import requests

    if not re.fullmatch(r"[0-9]+", tenant) or not re.fullmatch(r"[\w-]+", connector):
        raise ValueError("Invalid AFAS environment or connector")
    base = f"https://{tenant}.rest.afas.online/ProfitRestServices"

    def request(method, path, **kwargs):
        try:
            response = requests.request(method, f"{base}/{path}", timeout=60,
                                        allow_redirects=False, **kwargs)
            if response.status_code != 200:
                raise RuntimeError(f"AFAS HTTP {response.status_code}")
            result = response.json()
            if isinstance(result, dict):
                return result
        except (requests.RequestException, ValueError):
            pass
        raise RuntimeError("AFAS request or JSON decoding failed")

    token = request("POST", "oauth/token", data={
        "grant_type": "client_credentials", "client_id": login, "client_secret": secret
    }).get("access_token")
    if not isinstance(token, str) or not token:
        raise ValueError("Missing AFAS access token")
    return request("GET", f"connectors/{connector}", params={"skip": -1, "take": -1},
                   headers={"Authorization": f"Bearer {token}"}).get("rows")


def load(client, source, rows):
    spec = SOURCES[source]
    table, fields = spec["table"], spec["columns"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("Empty or invalid AFAS batch")
    if any(not isinstance(row, dict) or set(row) != set(fields) for row in rows):
        raise ValueError(f"{source} schema mismatch")
    if source == "contracten":
        for key in ("Type_contract_code", "Type_contract"):
            if not any(row[key] is not None and str(row[key]).strip() for row in rows):
                raise ValueError(f"No usable values in {key}")
    batch = str(uuid4())
    columns = ", ".join(f"`{field}` Nullable(String)" for field in fields)
    client.command(f"""CREATE TABLE IF NOT EXISTS {table} (
        batch_id String, loaded_at DateTime64(3, 'UTC') DEFAULT now64(3), {columns}
    ) ENGINE = MergeTree ORDER BY (batch_id, loaded_at)""")
    records = [[batch, *(None if row[k] is None else str(row[k]) for k in fields)]
               for row in rows]
    client.insert(table, records, column_names=["batch_id", *fields])
    count = client.query(f"SELECT count() FROM {table} WHERE batch_id={{id:String}}",
                         parameters={"id": batch}).result_rows[0][0]
    if count != len(rows):
        raise ValueError("Incomplete raw insert")
    print(f"{source} batch={batch} rows={count}")


def install_views(client):
    for group in ("dimensions", "facts"):
        for path in sorted((ROOT / "sql" / group).glob("*.sql")):
            client.command(path.read_text().strip().rstrip(";"))
