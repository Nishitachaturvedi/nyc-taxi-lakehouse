"""
P27 — Synthetic CDC (Change Data Capture) source for a 'drivers' dimension.

Taxi trips are append-only, so to practice CDC + slowly-changing dimensions we
synthesize a dimension that CHANGES over time: INSERTs, UPDATEs (a driver moves
city), and DELETEs (a driver leaves) — each with an op-code and a sequence number
(ordering), like a database change log / DynamoDB Stream.

Usage:
  python3 data-gen/cdc_dimension.py --dry-run            # print change events
  python3 data-gen/cdc_dimension.py --out changes.jsonl  # write JSON lines
"""
import argparse
import json
import random
from datetime import datetime, timedelta, timezone

CITIES = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
NAMES = ["Alex", "Sam", "Jordan", "Taylor", "Riley", "Casey", "Morgan", "Jamie"]


def generate_changes(num_drivers: int = 5, seed: int = 42) -> list:
    """Deterministic stream of CDC change events (op: I/U/D)."""
    rnd = random.Random(seed)
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    changes, seq, state = [], 0, {}

    # INSERTs — each driver appears once.
    for d in range(1, num_drivers + 1):
        seq += 1
        name, city = rnd.choice(NAMES), rnd.choice(CITIES)
        state[d] = {"name": name, "city": city}
        changes.append({"seq": seq, "op": "I", "driver_id": d, "name": name,
                        "city": city, "change_time": (base + timedelta(hours=seq)).isoformat()})

    # UPDATEs — two drivers move city (full new row carried).
    for d in rnd.sample(range(1, num_drivers + 1), k=min(2, num_drivers)):
        seq += 1
        state[d]["city"] = rnd.choice(CITIES)
        changes.append({"seq": seq, "op": "U", "driver_id": d, "name": state[d]["name"],
                        "city": state[d]["city"], "change_time": (base + timedelta(hours=seq)).isoformat()})

    # DELETE — driver 1 leaves.
    seq += 1
    changes.append({"seq": seq, "op": "D", "driver_id": 1, "name": None,
                    "city": None, "change_time": (base + timedelta(hours=seq)).isoformat()})
    return changes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--drivers", type=int, default=5)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", help="write JSON lines to this path")
    args = ap.parse_args()

    changes = generate_changes(args.drivers)
    if args.out:
        with open(args.out, "w") as f:
            for c in changes:
                f.write(json.dumps(c) + "\n")
        print(f"wrote {len(changes)} changes to {args.out}")
    else:  # dry-run (default) prints
        for c in changes:
            print(json.dumps(c))


if __name__ == "__main__":
    main()
