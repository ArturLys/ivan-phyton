"""Plain Python DB-API (sqlite3): parameterized search of free rooms."""

import sqlite3
from datetime import date

FREE_ROOMS_SQL = """
SELECT r.number, r.room_type, r.price
FROM rooms AS r
WHERE (:room_type IS NULL OR r.room_type = :room_type)
  AND (:max_price IS NULL OR r.price <= :max_price)
  AND NOT EXISTS (
      SELECT 1 FROM reservations AS res
      WHERE res.room_id = r.id AND res.status = 'active'
        AND res.check_in < :check_out AND :check_in < res.check_out)
ORDER BY r.price, r.number
"""


def free_rooms(
    db_path: str,
    check_in: date,
    check_out: date,
    room_type: str | None = None,
    max_price: float | None = None,
) -> list[tuple[int, str, float]]:
    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.cursor()
        cursor.execute(
            FREE_ROOMS_SQL,
            {  # values are sent separately -> no SQL injection
                "check_in": check_in.isoformat(),
                "check_out": check_out.isoformat(),
                "room_type": room_type,
                "max_price": max_price,
            },
        )
        return [(int(n), str(t), float(p)) for n, t, p in cursor.fetchall()]
    finally:
        connection.close()
