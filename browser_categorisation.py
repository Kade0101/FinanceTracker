import asyncio
from ddgs import DDGS

SEARCH_SEMAPHORE = asyncio.Semaphore(4)

def _sync_ddgs_search(vendor: str, region: str = "au-en") -> str:
    with DDGS(timeout=5) as ddgs:
        try:
            hits = ddgs.text(
                f'"{vendor}" Business',
                region=region,
                backend="lite",
                max_results=3,
            )
            if hits:
                return " | ".join(f"{h['title']}: {h['body']}" for h in hits)
        except Exception:
            pass
    return ""

async def ddgs_search(vendor: str, region: str = "au-en") -> str:
    async with SEARCH_SEMAPHORE:
        try:
            return await asyncio.wait_for(
                asyncio.to_thread(_sync_ddgs_search, vendor, region),
                timeout=6.0,
            )
        except asyncio.TimeoutError:
            return ""

async def ddgs_search_many(vendor_names: list[str], region: str = "au-en") -> dict[str, str]:
    """Run multiple vendor searches concurrently and return {vendor: snippet}."""
    unique_vendors = list({v.strip() for v in vendor_names if len(v.strip()) > 3})
    tasks = [ddgs_search(v, region) for v in unique_vendors]
    results = await asyncio.gather(*tasks)
    return dict(zip(unique_vendors, results))
