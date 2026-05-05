import logging
import time

from src import api

INTERVAL_SECONDS = 30 * 60

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s"
)
logger = logging.getLogger(__name__)


def run_periodic_update():
    import os

    if os.path.exists("lockfile"):
        logger.warning("Update already running (lockfile exists). Exiting.")
        return

    open("lockfile", "w").close()

    while True:
        logger.info("Uruchamiam aktualizacje danych...")
        api.update_data()
        logger.info("Aktualizacja zakonczona. Kolejna za 30 minut.")
        time.sleep(INTERVAL_SECONDS)


if __name__ == "__main__":
    try:
        run_periodic_update()
    except KeyboardInterrupt:
        logger.info("Zatrzymano update.py przez uzytkownika.")
