from .base import insert_record


async def insert_medicine_refill(data: dict) -> int:

    days = data.get("number_of_days")

    if days is None:
        raise ValueError("number_of_days required")

    try:
        days = int(days)
    except (TypeError, ValueError):
        raise ValueError("number_of_days must be integer")

    return await insert_record(
        "medicine_refills",
        ["medicine_name", "number_of_days", "provider"],
        [
            data.get("medicine_name"),
            days,
            data.get("provider"),
        ],
    )