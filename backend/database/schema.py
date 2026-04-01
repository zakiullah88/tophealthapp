from database.pool import get_pool

TABLE_DDL = {
    "appointments": """
        CREATE TABLE IF NOT EXISTS appointments (
            id SERIAL PRIMARY KEY,
            time TIME,
            date DATE,
            created_at TIMESTAMP DEFAULT NOW(),
            provider VARCHAR(255),
            reason TEXT,
            status VARCHAR(50) DEFAULT 'scheduled'
        );
    """,
    "monitoring_requests": """
        CREATE TABLE IF NOT EXISTS monitoring_requests (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT NOW(),
            request_type VARCHAR(10)
        );
    """,
    "lab_orders": """
        CREATE TABLE IF NOT EXISTS lab_orders (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT NOW(),
            lab_script VARCHAR(255),
            provider VARCHAR(255),
            reason TEXT
        );
    """,
    "patient_statements": """
        CREATE TABLE IF NOT EXISTS patient_statements (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT NOW(),
            month VARCHAR(255)
        );
    """,
    "medicine_refills": """
        CREATE TABLE IF NOT EXISTS medicine_refills (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT NOW(),
            medicine_name VARCHAR(255),
            number_of_days INTEGER,
            provider VARCHAR(255)
        );
    """,
    "referrals": """
        CREATE TABLE IF NOT EXISTS referrals (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT NOW(),
            refer_from_provider VARCHAR(255),
            refer_to_provider VARCHAR(255),
            provider_specialty VARCHAR(255),
            reason TEXT
        );
    """,
    "clinical_requests": """
        CREATE TABLE IF NOT EXISTS clinical_requests (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT NOW(),
            details TEXT
        );
    """,
    "documents_requests": """
        CREATE TABLE IF NOT EXISTS documents_requests (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT NOW(),
            document_type VARCHAR(255)
        );
    """
}


async def init_tables():
    pool = await get_pool()
    async with pool.acquire() as conn:
        for ddl in TABLE_DDL.values():
            await conn.execute(ddl)