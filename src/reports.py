from src import database as db
import csv
import logging
import sqlite3
from datetime import datetime

logger = logging.getLogger(__name__)


def _build_report_filename(function_name):
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    return f"{function_name}_{timestamp}.csv"


def _write_csv_report(function_name, header, rows):
    filename = _build_report_filename(function_name)
    with open(filename, mode="w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(header)
        writer.writerows(rows)
    logger.info("Report saved to %s", filename)


def points_status():
    try:
        with db.connect_db() as conn:
            cursor = conn.cursor()

            cursor.execute("""SELECT COUNT(*) FROM points WHERE status = 'Operating'""")
            p_operating = cursor.fetchone()[0]

            cursor.execute("""SELECT COUNT(*) FROM points WHERE status != 'Operating'""")
            p_other = cursor.fetchone()[0]

        rows = [
            ("Operating", p_operating),
            ("Other", p_other),
        ]
        _write_csv_report(
            "points_status",
            ["status_group", "count"],
            rows
        )
    except sqlite3.OperationalError as exc:
        logger.error("Operational error in points_status: %s", exc)
    except sqlite3.DatabaseError as exc:
        logger.error("Database error in points_status: %s", exc)

def list_points(param):
    if param == 1:
        query = "SELECT name, status FROM points WHERE status != 'Operating'"
        title = "AWARIE/INNE"
    elif param == 0:
        query = "SELECT name FROM points WHERE status = 'Operating'"
        title = "SPRAWNE"
    else:
        print("\nBłędny parametr")
        return

    try:
        with db.connect_db() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            rows = cursor.fetchall()

        if param == 1:
            report_rows = rows
            report_header = ["name", "status"]
        else:
            report_rows = [(row[0],) for row in rows]
            report_header = ["name"]

        _write_csv_report("list_points", report_header, report_rows)
        logger.info("Wygenerowano raport '%s' (%s rekordow)", title, len(rows))

    except sqlite3.OperationalError as exc:
        logger.error("Operational error in list_points(param=%s): %s", param, exc)
    except sqlite3.DatabaseError as exc:
        logger.error("Database error in list_points(param=%s): %s", param, exc)

def get_threat_level(count):
    if count <=3:
        return "LOW"
    elif count <=6:
        return "MEDIUM"
    else:
        return "HIGH"

def top_unstable_lockers():
    try:
        with db.connect_db() as conn:
            cursor = conn.cursor()

            query = ("""
                SELECT points_name, COUNT(*) as ilosc 
                FROM points_change 
                WHERE field_name = 'status'
                AND created_at >= datetime('now', '-1 day')
                GROUP BY points_name 
                ORDER BY ilosc DESC, points_name
                LIMIT 10
            """)
            cursor.execute(query)
            wyniki = cursor.fetchall()

            query_total = ("""
                    SELECT COUNT(*)
                    FROM points_change 
                    WHERE field_name = 'status'
                    AND created_at >= datetime('now', '-1 day')
                """)
            cursor.execute(query_total)
            total_changes = cursor.fetchone()[0]

            if not wyniki:
                print("Brak danych o zmianach")
            else:
                print(f"{'Paczkomat':<15} | {'Ilość':<15} | {'Threat level':<15}")
                print("-" * 50)

                for point, count in wyniki:
                    print(f"{point:<15} | {count:<15} | {get_threat_level(count):<15}")

            print("-" * 50)
            print(f"Całkowita liczba zmian w ciągu ostatnich 24h: {total_changes}")
    except sqlite3.OperationalError as exc:
        logger.error("Operational error in top_unstable_lockers: %s", exc)
    except sqlite3.DatabaseError as exc:
        logger.error("Database error in top_unstable_lockers: %s", exc)

def last_changes():
    try:
        with db.connect_db() as conn:
            cursor = conn.cursor()

            query = ("""
                        SELECT points_name, created_at, old_value, new_value 
                        FROM points_change 
                        WHERE field_name = 'status'
                        AND created_at >= datetime('now', '-1 day')
                        ORDER BY created_at DESC, points_name
            """)
            cursor.execute(query)
            wyniki = cursor.fetchall()

            _write_csv_report(
                "last_changes",
                ["points_name", "created_at", "old_value", "new_value"],
                wyniki
            )
    except sqlite3.OperationalError as exc:
        logger.error("Operational error in last_changes: %s", exc)
    except sqlite3.DatabaseError as exc:
        logger.error("Database error in last_changes: %s", exc)

def failure_reasons_stats():
    try:
        with db.connect_db() as conn:
            cursor = conn.cursor()

            query = """
                SELECT new_value, COUNT(*) as ilosc
                FROM points_change
                WHERE field_name = 'status' 
                  AND new_value != 'Operating'
                  AND created_at >= datetime('now', '-7 days') -- Statystyka z ostatniego tygodnia
                GROUP BY new_value
                ORDER BY ilosc DESC
            """

            cursor.execute(query)
            wyniki = cursor.fetchall()

        print("\n--- NAJCZĘSTSZE STATUSY POZA 'OPERATING' ---")
        if not wyniki:
            print("Brak zarejestrowanych problemów w wybranym okresie.")
        else:
            print(f"{'Status błędu':<25} | {'Liczba wystąpień':<15}")
            print("-" * 45)
            for status, count in wyniki:
                print(f"{status:<25} | {count:<15}")
    except sqlite3.OperationalError as exc:
        logger.error("Operational error in failure_reasons_stats: %s", exc)
    except sqlite3.DatabaseError as exc:
        logger.error("Database error in failure_reasons_stats: %s", exc)

def detect_flapping(threshold=5):
    try:
        with db.connect_db() as conn:
            cursor = conn.cursor()
            query = """
                SELECT points_name, COUNT(*) as ilosc 
                FROM points_change 
                WHERE field_name = 'status'
                AND created_at >= datetime('now', '-1 day')
                GROUP BY points_name 
                HAVING ilosc > ?
                ORDER BY ilosc DESC
            """
            cursor.execute(query, (threshold,))
            wyniki = cursor.fetchall()

            if not wyniki:
                print(f"\nBrak paczkomatów przekraczających próg {threshold} zmian.")
            else:
                print(f"\n--- ALERTY FLAPPINGU (> {threshold} zmian) ---")
                for point, count in wyniki:
                    print(f"ALARM: {point} zmienił status {count} razy!")
    except sqlite3.OperationalError as exc:
        logger.error("Operational error in detect_flapping(threshold=%s): %s", threshold, exc)
    except sqlite3.DatabaseError as exc:
        logger.error("Database error in detect_flapping(threshold=%s): %s", threshold, exc)

if __name__ == "__main__":
    #points_status()
    #list_points(1)
    #list_points(0)
    #list_points(2)
    #top_unstable_lockers()
    last_changes()
    detect_flapping()
    failure_reasons_stats()