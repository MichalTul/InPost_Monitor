from src import api, reports
import logging
import sqlite3
import requests
import os

def clear():
    os.system("cls" if os.name == "nt" else "clear")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s"
)
logger = logging.getLogger(__name__)

while True:
    clear()
    try:
        wynik = int(input("\nWybierz jakie działanie chcesz wykonać:\n\t1 - Aktualizacja danych w bazie\n\t2 - Status "
                      "wszystkich paczkomatów\n\t3 - Lista paczkomatów sprawnych\n\t4 - Lista paczkomatów z "
                      "problemami\n\t5 - TOP 10 najbardziej niestabilnych paczkomatów w ciągu ostatnich 24h\n\t6 - "
                      "Ostatnie zmiany statusu\n\t7 - Statystyka systemu\n\t8 - Wykryj niestabilne (flapping)\n\t0 - "
                      "Koniec: "))
    except ValueError:
        print("\nPodaj cyfrę od 0 do 8")
        continue
    except KeyboardInterrupt:
        print("\nPrzerwano przez użytkownika.")
        break
    except EOFError:
        print("\nBrak danych wejściowych. Kończę działanie.")
        break

    try:
        match wynik:
            case 1:
                api.update_data()
            case 2:
                reports.points_status()
            case 3:
                reports.list_points(0)
            case 4:
                reports.list_points(1)
            case 5:
                reports.top_unstable_lockers()
            case 6:
                reports.last_changes()
            case 7:
                reports.failure_reasons_stats()
            case 8:
                reports.detect_flapping()
            case 0:
                break
            case _:
                print("\nPodaj cyfrę od 0 do 8")
    except (requests.RequestException, sqlite3.DatabaseError, KeyError, TypeError, ValueError) as exc:
        logger.error("Operacja nie powiodła się: %s", exc)
    except Exception:
        logger.exception("Nieoczekiwany błąd podczas obsługi polecenia")