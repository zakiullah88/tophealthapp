from .base import insert_record


async def insert_monitoring(data: dict) -> int:
    request_type = data.get("request_type")

    if not request_type:
        raise ValueError("request_type is required")

    return await insert_record(
        "monitoring_requests",
        ["request_type"],
        [request_type],
    )