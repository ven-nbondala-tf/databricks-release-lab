"""Order events for the examples. The same events go through every producer, so the formats can be compared."""
import random
import time

EVENT_TYPES = ["order_placed", "payment_captured", "order_shipped", "order_delivered"]


def make_events(n=1000, prefix="evt", seed=7):
    """Return n order events as dicts. event_time is in epoch microseconds, which is what a TIMESTAMP column takes in JSON."""
    rnd = random.Random(seed)
    base = int(time.time() * 1_000_000)
    out = []
    for i in range(n):
        order = i // 4  # four events per order
        out.append({
            "event_id": f"{prefix}-{i:05d}",
            "order_id": f"ord-{order:05d}",
            "customer_id": f"cus-{rnd.randrange(80):03d}",
            "event_type": EVENT_TYPES[i % 4],
            "amount": round(rnd.uniform(5, 250), 2),
            "currency": rnd.choice(["USD", "EUR", "GBP"]),
            "event_time": base + i * 1000,
        })
    return out
