from .base import insert_record


async def insert_lab_order(data: dict) -> int:
    return await insert_record(
        "lab_orders",
        ["lab_script", "provider", "reason"],
        [
            data.get("lab_script"),
            data.get("provider"),
            data.get("reason"),
        ],
    )