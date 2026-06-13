# repository/search_index.py — Search index sync mock
# Renamed from elastic_mock.py; simulates async write to a search engine.
import asyncio
import logging

logger = logging.getLogger("search_index")

async def sync_to_search(
    table_id: str,
    state:    str,
    date:     str = None,
    time_slot: str = None,
):
    """Simulates an async write to a search / analytics back-end."""
    await asyncio.sleep(0.05)
    logger.info(
        "[SearchIndex] table=%s state=%s date=%s slot=%s",
        table_id, state, date, time_slot,
    )
