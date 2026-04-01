from .base import insert_record

async def insert_referral(data: dict) -> int:
    return await insert_record(
        "referrals",
        ["refer_from_provider", "refer_to_provider", "provider_specialty", "reason"],  # match DB
        [
            data.get("refer_from"),
            data.get("refer_to"),
            data.get("specialty"),  # intent JSON key stays 'specialty'
            data.get("reason"),
        ],
    )