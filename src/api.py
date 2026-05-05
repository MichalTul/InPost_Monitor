import logging
import sqlite3

import requests
from concurrent.futures import ThreadPoolExecutor
from src import database as db

logger = logging.getLogger(__name__)


def fetch_page(page):
    url = "https://api-global-points.easypack24.net/v1/points"
    try:
        response = requests.get(url, params={"page": page}, timeout=10)
        response.raise_for_status()
        return response.json().get("items", [])
    except requests.Timeout:
        logger.warning("Timeout while fetching page %s", page)
        raise
    except requests.ConnectionError:
        logger.warning("Connection error while fetching page %s", page)
        raise
    except requests.HTTPError as exc:
        logger.error("HTTP error while fetching page %s: %s", page, exc)
        raise
    except ValueError:
        logger.error("Invalid JSON payload while fetching page %s", page)
        raise
    except requests.RequestException as exc:
        logger.error("Unexpected request error while fetching page %s: %s", page, exc)
        raise


def fetch_all_points_parallel(total_pages):
    all_points = []

    with ThreadPoolExecutor(max_workers=10) as executor:
        results = executor.map(fetch_page, range(1, total_pages + 1))

    for items in results:
        all_points.extend(items)

    return all_points

def load_existing_points(cursor):
    cursor.execute("""
        SELECT name, status,
               locker_availability_a,
               locker_availability_b,
               locker_availability_c
        FROM points
    """)

    return {
        row[0]: {
            "status": row[1],
            "a": row[2],
            "b": row[3],
            "c": row[4]
        }
        for row in cursor.fetchall()
    }

def update_data():
    conn = None
    try:
        url = "https://api-global-points.easypack24.net/v1/points"

        response = requests.get(url, params={"page": 1}, timeout=10)
        response.raise_for_status()

        total_pages = response.json()['total_pages']
        logger.info("Total pages: %s", total_pages)

        logger.info("Pobieranie wszystkich danych rownolegle...")
        all_points = fetch_all_points_parallel(total_pages)
        logger.info("Pobrano %s punktow", len(all_points))

        conn = db.connect_db()
        cursor = conn.cursor()

        existing_points = load_existing_points(cursor)

        to_insert = []
        to_update = []
        to_changes = []

        for p in all_points:
            name = p['name']
            new_status = p['status']

            details = p.get('locker_availability', {}).get('details', {})
            new_a = details.get('A', 'NO_DATA')
            new_b = details.get('B', 'NO_DATA')
            new_c = details.get('C', 'NO_DATA')

            city = p['address_details']['city']
            province = p['address_details']['province']
            is_247 = p['location_247']
            easy_access = p['easy_access_zone']

            old = existing_points.get(name)

            if old is None:
                to_insert.append((
                    name, city, province, new_status,
                    new_a, new_b, new_c, is_247, easy_access
                ))
                continue

            updates = {}
            changed = False

            if old["status"] != new_status:
                to_changes.append((name, "status", old["status"], new_status))
                updates["status"] = new_status
                changed = True

            if old["a"] != new_a:
                to_changes.append((name, "locker_availability_a", old["a"], new_a))
                updates["a"] = new_a
                changed = True

            if old["b"] != new_b:
                to_changes.append((name, "locker_availability_b", old["b"], new_b))
                updates["b"] = new_b
                changed = True

            if old["c"] != new_c:
                to_changes.append((name, "locker_availability_c", old["c"], new_c))
                updates["c"] = new_c
                changed = True

            if changed:
                to_update.append((
                    updates.get("status", old["status"]),
                    updates.get("a", old["a"]),
                    updates.get("b", old["b"]),
                    updates.get("c", old["c"]),
                    name
                ))

        if to_insert:
            cursor.executemany("""
                INSERT INTO points (
                    name, city, province, status,
                    locker_availability_a,
                    locker_availability_b,
                    locker_availability_c,
                    is_247, has_easy_access
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, to_insert)

        if to_update:
            cursor.executemany("""
                UPDATE points
                SET status = ?,
                    locker_availability_a = ?,
                    locker_availability_b = ?,
                    locker_availability_c = ?,
                    last_seen = CURRENT_TIMESTAMP
                WHERE name = ?
            """, to_update)

        if to_changes:
            cursor.executemany("""
                INSERT INTO points_change (
                    points_name, field_name, old_value, new_value
                ) VALUES (?, ?, ?, ?)
            """, to_changes)

        conn.commit()

        logger.info("Nowe: %s", len(to_insert))
        logger.info("Zmienione: %s", len(to_update))

    except requests.Timeout:
        logger.error("Timeout while loading first API page")
    except requests.ConnectionError:
        logger.error("Connection error while loading first API page")
    except requests.HTTPError as exc:
        logger.error("HTTP error while loading API data: %s", exc)
    except requests.RequestException as exc:
        logger.error("Request error while loading API data: %s", exc)
    except (KeyError, TypeError, ValueError) as exc:
        logger.error("Invalid API payload shape: %s", exc)
    except sqlite3.IntegrityError as exc:
        logger.error("Database integrity error: %s", exc)
        if conn:
            conn.rollback()
    except sqlite3.OperationalError as exc:
        logger.error("Database operational error: %s", exc)
        if conn:
            conn.rollback()
    except sqlite3.DatabaseError as exc:
        logger.error("Database error: %s", exc)
        if conn:
            conn.rollback()
    except Exception:
        logger.exception("Unexpected system error in update_data")
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    update_data()