"""Central Prometheus metric definitions, incremented directly from the
request path (not just computed on scrape) so counters reflect true
cumulative totals even between scrapes.
"""
from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

MESSAGES_PRODUCED = Counter(
    "eventhorizon_messages_produced_total", "Total messages produced", ["topic", "partition"]
)
MESSAGES_CONSUMED = Counter(
    "eventhorizon_messages_consumed_total", "Total messages consumed", ["topic", "partition"]
)
PRODUCE_LATENCY = Histogram(
    "eventhorizon_produce_latency_seconds", "Time spent appending a record to the log"
)
TOPICS_TOTAL = Gauge("eventhorizon_topics_total", "Number of topics")
PARTITIONS_TOTAL = Gauge("eventhorizon_partitions_total", "Number of partitions")
ISR_SIZE = Gauge("eventhorizon_isr_size", "Current ISR size for a partition", ["topic", "partition"])
CONSUMER_LAG = Gauge("eventhorizon_consumer_lag", "Consumer lag per group/partition", ["group", "partition"])
BROKERS_ALIVE = Gauge("eventhorizon_brokers_alive", "Number of brokers currently considered alive")
