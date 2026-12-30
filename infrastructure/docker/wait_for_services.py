import os
import socket
import time


def wait_for(host: str, port: int, label: str, attempts: int = 60) -> None:
    for attempt in range(attempts):
        try:
            with socket.create_connection((host, port), timeout=2):
                print(f"{label} is ready", flush=True)
                return
        except OSError:
            if attempt == attempts - 1:
                raise RuntimeError(f"{label} did not become ready") from None
            time.sleep(1)


wait_for(
    os.environ.get("POSTGRES_HOST", "postgres"),
    int(os.environ.get("POSTGRES_PORT", "5432")),
    "PostgreSQL",
)
wait_for(os.environ.get("REDIS_HOST", "redis"), 6379, "Redis")
