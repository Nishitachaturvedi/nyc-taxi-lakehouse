"""
P25 — Synthetic real-time trip-event generator.

NYC taxi data is monthly batch files; to practice STREAMING we synthesize live
"trip events" shaped like taxi trips and send them to Kinesis Data Streams.

Usage:
  # No AWS — just print events (verify locally):
  python3 data-gen/trip_events.py --dry-run --count 5
  # Real: send to a Kinesis stream (needs AWS creds + boto3):
  python3 data-gen/trip_events.py --stream tlc-lakehouse-trip-events --count 200 --rate 20
"""
import argparse
import json
import random
import time
from datetime import datetime, timezone

ZONES = list(range(1, 264))         # taxi zone location ids
PAYMENT_TYPES = [1, 2, 3, 4]


def generate_event(i: int) -> dict:
    """Build one synthetic trip event (a plain dict)."""
    return {
        "event_id": f"evt-{i}",
        "event_time": datetime.now(timezone.utc).isoformat(),
        "vendor_id": random.choice([1, 2]),
        "pickup_location_id": random.choice(ZONES),
        "dropoff_location_id": random.choice(ZONES),
        "passenger_count": random.randint(1, 4),
        "trip_distance": round(random.uniform(0.5, 20.0), 2),
        "fare_amount": round(random.uniform(3.0, 80.0), 2),
        "payment_type": random.choice(PAYMENT_TYPES),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stream", help="Kinesis stream name (omit with --dry-run)")
    ap.add_argument("--count", type=int, default=100, help="number of events")
    ap.add_argument("--rate", type=float, default=10.0, help="events per second")
    ap.add_argument("--dry-run", action="store_true", help="print events instead of sending")
    args = ap.parse_args()

    client = None
    if not args.dry_run:
        import boto3  # imported lazily so --dry-run needs no boto3/AWS
        client = boto3.client("kinesis")

    delay = 1.0 / args.rate if args.rate > 0 else 0
    for i in range(args.count):
        event = generate_event(i)
        if args.dry_run:
            print(json.dumps(event))
        else:
            client.put_record(
                StreamName=args.stream,
                Data=(json.dumps(event) + "\n").encode("utf-8"),
                # PartitionKey controls which shard a record lands on; using the
                # pickup location spreads load and keeps a location's events ordered.
                PartitionKey=str(event["pickup_location_id"]),
            )
        if delay:
            time.sleep(delay)

    if not args.dry_run:
        print(f"sent {args.count} events to {args.stream}")


if __name__ == "__main__":
    main()
