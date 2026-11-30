"""Запуск inventory_api и analytics_worker в одном терминале."""

import subprocess
import sys
import time

MODULES = ("analytics_worker", "inventory_api")


def _stop(processes: list[subprocess.Popen[bytes]]) -> None:
    for process in processes:
        if process.poll() is None:
            process.terminate()
    for process in processes:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


def main() -> None:
    processes = [subprocess.Popen([sys.executable, "-m", module]) for module in MODULES]
    try:
        while True:
            for process in processes:
                code = process.poll()
                if code is not None:
                    raise SystemExit(code)
            time.sleep(0.2)
    except KeyboardInterrupt:
        raise SystemExit(0) from None
    finally:
        _stop(processes)


if __name__ == "__main__":
    main()
