from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parents[1]


def run(command: list[str], env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=PROJECT_ROOT, env=env, check=True, timeout=180)


def run_expected_failure(command: list[str], env: dict[str, str]) -> None:
    result = subprocess.run(command, cwd=PROJECT_ROOT, env=env, check=False, timeout=180)
    assert result.returncode != 0


def run_concurrently(command: list[str], env: dict[str, str]) -> None:
    processes = [
        subprocess.Popen(
            command,
            cwd=PROJECT_ROOT,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        for _ in range(2)
    ]
    for process in processes:
        output, _ = process.communicate(timeout=180)
        assert process.returncode == 0, output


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

    try:
        run(["docker", "compose", "down", "-v"], environment)
        run(["docker", "compose", "up", "-d"], environment)
        run([sys.executable, "scripts/wait.py"], environment)
        run([sys.executable, "scripts/bootstrap.py"], environment)
        run([sys.executable, "scripts/load_demo.py", "--batch-id", "integration-a"], environment)
        run([sys.executable, "scripts/load_demo.py", "--batch-id", "integration-b"], environment)
        run([sys.executable, "scripts/load_demo.py", "--batch-id", "integration-a"], environment)
        run_concurrently(
            [sys.executable, "scripts/load_demo.py", "--batch-id", "integration-concurrent"],
            environment,
        )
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
    finally:
        subprocess.run(
            ["docker", "compose", "down", "-v"],
            cwd=PROJECT_ROOT,
            env=environment,
            check=False,
            timeout=180,
        )
