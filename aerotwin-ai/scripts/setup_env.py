"""Create private local demo credentials without overwriting an existing environment."""

import os, secrets
from pathlib import Path

path = Path(".env")
if path.exists():
    raise SystemExit(
        ".env already exists. Your current credentials remain in that file."
    )
with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
    for key in ("POSTGRES_PASSWORD", "OPERATOR_PASSWORD", "ADMIN_PASSWORD"):
        f.write(key + "=" + secrets.token_hex(24) + "\n")
    f.write(
        "UI_ORIGIN=http://localhost:3000\nNEXT_PUBLIC_API_URL=http://localhost:8000\n"
    )
print("Created .env. Use its OPERATOR_PASSWORD to sign in.")
