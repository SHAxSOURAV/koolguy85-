"""Reusable database utility functions for chunked queries and bulk operations."""

from typing import Any, Iterable, List, Sequence
from motor.motor_asyncio import AsyncIOMotorCollection


def chunk_sequence(seq: Sequence[Any], chunk_size: int = 500) -> Iterable[Sequence[Any]]:
    """Yield successive chunks of size chunk_size from a sequence."""
    for i in range(0, len(seq), chunk_size):
        yield seq[i : i + chunk_size]


async def chunked_delete_many(
    col: AsyncIOMotorCollection,
    field_name: str,
    id_list: Sequence[Any],
    chunk_size: int = 500,
) -> int:
    """Deletes documents in chunks to prevent large single-operation query planner degradation and lock contention."""
    if not id_list:
        return 0
    deleted_total = 0
    for chunk in chunk_sequence(id_list, chunk_size):
        res = await col.delete_many({field_name: {"$in": list(chunk)}})
        deleted_total += getattr(res, "deleted_count", 0)
    return deleted_total
