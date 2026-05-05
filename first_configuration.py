from src import database as create
from src import api
import logging
import sqlite3

import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s"
)
logger = logging.getLogger(__name__)


def run_initial_configuration():
    logger.info("Rozpoczynam konfiguracje wstepna bazy danych...")
    create.create_table()
    create.create_table_change()
    logger.info("Baza danych 'paczkomaty.db' zostala utworzona poprawnie.")

    logger.info("Pobieram pierwsze dane startowe...")
    api.update_data()
    logger.info("Konfiguracja i pierwsze pobieranie zakonczone powodzeniem!")


if __name__ == "__main__":
    try:
        run_initial_configuration()
    except sqlite3.DatabaseError as exc:
        logger.error("Blad bazy danych podczas konfiguracji: %s", exc)
    except requests.RequestException as exc:
        logger.error("Blad API podczas konfiguracji: %s", exc)
    except (KeyError, TypeError, ValueError) as exc:
        logger.error("Niepoprawny format danych API: %s", exc)
    except KeyboardInterrupt:
        logger.warning("Przerwano konfiguracje przez uzytkownika")
    except Exception:
        logger.exception("Nieoczekiwany blad konfiguracji")
