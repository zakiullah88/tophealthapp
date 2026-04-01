from datetime import date as Date, time as Time
from .base import insert_record


async def insert_appointment(data: dict) -> int:

    d = Date.fromisoformat(data["date"])

    h, m = map(int, data["time"].split(":"))
    t = Time(h, m)

    return await insert_record(
        "appointments",
        ["provider", "date", "time", "reason", "status"],
        [
            data["provider"],
            d,
            t,
            data["reason"],
            data["status"],
        ],
    )