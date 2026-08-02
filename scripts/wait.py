from __future__ import annotations

import time
from urllib.error import URLError
from urllib.request import urlopen

CHECKS = (
    ("Iceberg REST Catalog", "http://localhost:8181/v1/config"),
    ("ClickHouse", "http://localhost:8123/ping"),
)


def main() -> None:
    deadline = time.monotonic() + 60
    pending = dict(CHECKS)
    while pending and time.monotonic() < deadline:
        for name, url in tuple(pending.items()):
            try:
                with urlopen(url, timeout=2) as response:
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

