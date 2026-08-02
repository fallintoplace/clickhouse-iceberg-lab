from __future__ import annotations

import os
import time
from base64 import b64encode
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


def dotenv_values() -> dict[str, str]:
    values: dict[str, str] = {}
    path = Path(".env")
    if not path.exists():
        return values
    for raw_line in path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[name.strip()] = value
    return values


def checks() -> tuple[tuple[str, Request], ...]:
    dotenv = dotenv_values()

    def setting(name: str, default: str) -> str:
        return os.getenv(name, dotenv.get(name, default))

    clickhouse_url = setting("CLICKHOUSE_HTTP_URL", "http://localhost:8123").rstrip("/") + "/ping"
    clickhouse_request = Request(clickhouse_url)
    credentials = f"{setting('CLICKHOUSE_USER', 'default')}:{setting('CLICKHOUSE_PASSWORD', '')}".encode()
    clickhouse_request.add_header("Authorization", "Basic " + b64encode(credentials).decode())
    return (
        (
            "Iceberg REST Catalog",
            Request(setting("ICEBERG_REST_URI", "http://localhost:8181").rstrip("/") + "/v1/config"),
        ),
        ("ClickHouse", clickhouse_request),
    )


def main() -> None:
    deadline = time.monotonic() + 60
    pending = dict(checks())
    while pending and time.monotonic() < deadline:
        for name, request in tuple(pending.items()):
            try:
                with urlopen(request, timeout=2) as response:
                    if response.status == 200:
                        print(f"{name} is ready")
                        del pending[name]
            except (OSError, URLError):
                pass
        if pending:
            time.sleep(1)
    if pending:
        raise SystemExit("services did not become ready: " + ", ".join(pending))


if __name__ == "__main__":
    main()
