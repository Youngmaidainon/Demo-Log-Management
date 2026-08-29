"""Threat Intelligence fetcher and cache."""

import asyncio
import logging
import httpx

logger = logging.getLogger(__name__)

FEED_URL = "https://rules.emergingthreats.net/blockrules/compromised-ips.txt"
_blocklist: set[str] = set()


async def update_threat_intel() -> None:
    """Fetch the latest compromised IP blocklist from EmergingThreats."""
    global _blocklist
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(FEED_URL)
            resp.raise_for_status()
            
        new_list = {
            line.strip()
            for line in resp.text.splitlines()
            if line.strip() and not line.startswith("#")
        }
        
        if new_list:
            _blocklist = new_list
            logger.info(f"Threat intel feed updated successfully, cached {len(_blocklist)} IPs")
    except Exception as e:
        logger.warning(f"Threat intel feed update failed, keeping stale cache: {e}")


def enrich_threat_intel(ip: str) -> dict | None:
    """Check if IP is in the compromised blocklist."""
    if ip in _blocklist:
        return {"feed": "emergingthreats_compromised_ips", "category": "compromised_host"}
    return None
