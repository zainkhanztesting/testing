import aioodbc
import logging
from typing import List, Dict, Any

logger = logging.getLogger("store.database")

class DatabaseStore:
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self.pool: aioodbc.Pool | None = None

    async def connect(self):
        self.pool = await aioodbc.create_pool(
            dsn=self.connection_string,
            minsize=1,
            maxsize=10,
            autocommit=True
        )
        logger.info("Connected to AWS RDS SQL Server!")

    async def disconnect(self):
        if self.pool:
            self.pool.close()
            await self.pool.wait_closed()

    async def execute_read_query(self, query: str) -> List[Dict[str, Any]]:
        if not self.pool:
            raise RuntimeError("Database pool not connected.")

        async with self.pool.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(query)
                if not cursor.description:
                    return []
                columns = [column[0] for column in cursor.description]
                rows = await cursor.fetchall()
                return [dict(zip(columns, row)) for row in rows]