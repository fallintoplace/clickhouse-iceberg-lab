from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parents[1]


def run(command: list[str], env: dict[str, str]) -> None:
    subprocess.run(command, cwd=PROJECT_ROOT, env=env, check=True)


def run_expected_failure(command: list[str], env: dict[str, str]) -> None:
    result = subprocess.run(command, cwd=PROJECT_ROOT, env=env, check=False)
    assert result.returncode != 0


@pytest.mark.integration
def test_should_preserve_catalog_and_data_if_the_stack_restarts():
    if os.getenv("RUN_INTEGRATION") != "1":
        pytest.skip("set RUN_INTEGRATION=1 to run the destructive Docker integration test")

    environment = os.environ.copy()
    environment.update(
        {
            "CLICKHOUSE_DATABASE": "analytics",
            "CLICKHOUSE_NATIVE_TABLE": "trades",
            "CLICKHOUSE_CATALOG_DATABASE": "lakehouse",
            "ICEBERG_NAMESPACE": "market",
            "ICEBERG_TABLE": "trades",
            "BATCH_ID": "integration-a",
        }
    )

    run(["docker", "compose", "down", "-v"], environment)
    run(["docker", "compose", "up", "-d"], environment)
    run([sys.executable, "scripts/wait.py"], environment)
    run([sys.executable, "scripts/bootstrap.py"], environment)
    run([sys.executable, "scripts/load_demo.py", "--batch-id", "integration-a"], environment)
    run([sys.executable, "scripts/load_demo.py", "--batch-id", "integration-b"], environment)
    run([sys.executable, "scripts/load_demo.py", "--batch-id", "integration-a"], environment)
    run_expected_failure(
        [
            sys.executable,
            "scripts/load_demo.py",
            "--batch-id",
            "integration-fault",
            "--fail-after-iceberg",
        ],
        environment,
    )
    run([sys.executable, "scripts/load_demo.py", "--batch-id", "integration-fault"], environment)
    run([sys.executable, "scripts/verify.py", "--require-time-travel"], environment)

    run(["docker", "compose", "down"], environment)
    run(["docker", "compose", "up", "-d"], environment)
    run([sys.executable, "scripts/wait.py"], environment)
    run([sys.executable, "scripts/verify.py", "--require-time-travel"], environment)
