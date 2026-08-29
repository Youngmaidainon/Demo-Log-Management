"""Metrics service for tracking operational ingestion health."""

import json
import logging
import asyncio
from app.database import get_pool

logger = logging.getLogger(__name__)

class IngestionMetrics:
    def __init__(self):
        self.events_processed = 0
        self.normalization_failures = 0
        self.duplicates_skipped = 0
        self.events_inserted = 0
        self.insert_latencies = []
        self.batch_sizes = []
        
        # Vector metrics
        self.vector_events_in = 0
        self.vector_events_out = 0
        self.vector_errors = 0
        
        self.lock = asyncio.Lock()

    async def record_batch(self, processed: int, inserted: int, skipped: int, failures: int, latency_ms: float):
        async with self.lock:
            self.events_processed += processed
            self.events_inserted += inserted
            self.duplicates_skipped += skipped
            self.normalization_failures += failures
            
            self.insert_latencies.append(latency_ms)
            if len(self.insert_latencies) > 100:
                self.insert_latencies.pop(0)
                
            self.batch_sizes.append(processed)
            if len(self.batch_sizes) > 100:
                self.batch_sizes.pop(0)

    async def update_vector_metrics(self, events: list[dict]):
        async with self.lock:
            # Parse the relevant Vector internal metrics (cumulative counters):
            for event in events:
                name = event.get("name")
                tags = event.get("tags", {})
                val = event.get("counter", {}).get("value") or event.get("gauge", {}).get("value")
                
                if val is None:
                    continue
                    
                if name == "component_received_events_total" and tags.get("component_id") in ["http_input", "syslog_udp_input", "syslog_tcp_input"]:
                    self.vector_events_in += val
                elif name == "component_sent_events_total" and tags.get("component_id") == "fastapi_sink":
                    self.vector_events_out += val
                elif name == "component_errors_total" and tags.get("component_id") == "fastapi_sink":
                    self.vector_errors += val

    async def get_snapshot(self) -> dict:
        async with self.lock:
            avg_latency = sum(self.insert_latencies) / len(self.insert_latencies) if self.insert_latencies else 0
            avg_batch = sum(self.batch_sizes) / len(self.batch_sizes) if self.batch_sizes else 0
            
            return {
                "events_processed_total": self.events_processed,
                "events_inserted_total": self.events_inserted,
                "duplicates_skipped_total": self.duplicates_skipped,
                "normalization_failures_total": self.normalization_failures,
                "insert_latency_ms_avg": round(avg_latency, 2),
                "batch_size_avg": round(avg_batch, 2),
                "vector_events_in": self.vector_events_in,
                "vector_events_out": self.vector_events_out,
                "vector_errors": self.vector_errors
            }

    async def flush_to_db(self):
        """Flush the current metrics snapshot to PostgreSQL."""
        snapshot = await self.get_snapshot()
        pool = await get_pool()
        if pool:
            try:
                async with pool.acquire() as conn:
                    await conn.execute(
                        "INSERT INTO system_metrics (component, metrics) VALUES ($1, $2)",
                        "fastapi_ingest",
                        json.dumps(snapshot)
                    )
            except Exception as e:
                logger.error(f"Failed to flush metrics to DB: {e}")

# Global singleton
metrics_manager = IngestionMetrics()
