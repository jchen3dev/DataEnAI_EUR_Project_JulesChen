"""Generate secrets once, locally. Never print the resulting environment."""
import base64
import os
import secrets
from pathlib import Path

target = Path(__file__).resolve().parents[1] / ".env"
with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as out:
    for key in ("PG_PASSWORD", "CH_PASSWORD", "JWT_SECRET", "N8N_KEY", "MONITOR_PASSWORD"):
        print(f"{key}={secrets.token_hex(32)}", file=out)
    print("FERNET_KEY=" + base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(), file=out)
