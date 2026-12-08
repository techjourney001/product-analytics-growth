"""Generate a synthetic e-commerce product dataset.

Writes three CSV files:
  users.csv   one row per user: signup date, acquisition channel, device, country
  events.csv  product events: session_start, search, product_view, add_to_cart,
              checkout_start, purchase
  orders.csv  one row per purchase, with order value

The data has built-in patterns so the analysis has something real to find:
  - Each user's activity decays over time at their own rate (drives retention and churn).
  - Acquisition channels differ in engagement (referral and email users are the most engaged).
  - Mobile users drop off more at the cart and checkout steps.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import DATA_END, RAW_DIR, SIGNUP_DAYS, SIGNUP_START

CHANNELS = ["organic", "paid_search", "social", "email", "referral"]
CHANNEL_SHARE = [0.30, 0.25, 0.20, 0.15, 0.10]
CHANNEL_ENGAGEMENT = {"organic": 1.0, "paid_search": 0.85, "social": 0.65, "email": 1.15, "referral": 1.3}
DEVICES = ["mobile", "desktop"]
DEVICE_SHARE = [0.6, 0.4]
COUNTRIES = ["UK", "IE", "FR", "DE", "NL"]
COUNTRY_SHARE = [0.55, 0.10, 0.15, 0.12, 0.08]

# Probability of reaching each funnel step within a session
P_SEARCH = 0.55
P_VIEW_AFTER_SEARCH = 0.90
P_VIEW_NO_SEARCH = 0.70
P_CART = {"mobile": 0.22, "desktop": 0.30}
P_CHECKOUT = 0.55
P_PURCHASE = {"mobile": 0.55, "desktop": 0.70}


def simulate(n_users: int = 10_000, seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)

    signup_offsets = rng.integers(0, SIGNUP_DAYS, n_users)
    users = pd.DataFrame({
        "user_id": np.arange(1, n_users + 1),
        "signup_date": (SIGNUP_START + pd.to_timedelta(signup_offsets, unit="D")).strftime("%Y-%m-%d"),
        "channel": rng.choice(CHANNELS, n_users, p=CHANNEL_SHARE),
        "device": rng.choice(DEVICES, n_users, p=DEVICE_SHARE),
        "country": rng.choice(COUNTRIES, n_users, p=COUNTRY_SHARE),
    })

    total_days = (DATA_END - SIGNUP_START).days + 1
    ev_user, ev_session, ev_type, ev_sec = [], [], [], []
    orders = []
    session_id = 0

    def add(user_id: int, sid: int, event_type: str, sec: int) -> None:
        ev_user.append(user_id)
        ev_session.append(sid)
        ev_type.append(event_type)
        ev_sec.append(sec)

    for user_id, offset, channel, device in zip(
        users["user_id"], signup_offsets, users["channel"], users["device"]
    ):
        engagement = rng.gamma(shape=2.0, scale=0.5) * CHANNEL_ENGAGEMENT[channel]
        base_p = min(0.7, 0.25 * engagement)        # chance of being active on a given day
        decay = rng.uniform(0.01, 0.08)             # how fast this user loses interest
        n_days = total_days - offset
        p_active = base_p * np.exp(-decay * np.arange(n_days))
        active = rng.random(n_days) < p_active
        active[0] = True                            # every user is active on signup day

        for day in np.flatnonzero(active):
            day_start = int(offset + day) * 86_400
            for _ in range(1 + rng.poisson(0.4)):
                session_id += 1
                sec = day_start + int(rng.integers(0, 82_800))
                add(user_id, session_id, "session_start", sec)

                searched = rng.random() < P_SEARCH
                if searched:
                    sec += int(rng.integers(5, 60))
                    add(user_id, session_id, "search", sec)
                p_view = P_VIEW_AFTER_SEARCH if searched else P_VIEW_NO_SEARCH
                if rng.random() >= p_view:
                    continue
                sec += int(rng.integers(5, 120))
                add(user_id, session_id, "product_view", sec)
                if rng.random() >= P_CART[device]:
                    continue
                sec += int(rng.integers(10, 300))
                add(user_id, session_id, "add_to_cart", sec)
                if rng.random() >= P_CHECKOUT:
                    continue
                sec += int(rng.integers(10, 300))
                add(user_id, session_id, "checkout_start", sec)
                if rng.random() >= P_PURCHASE[device]:
                    continue
                sec += int(rng.integers(30, 300))
                add(user_id, session_id, "purchase", sec)
                orders.append((user_id, session_id, sec, round(float(rng.lognormal(np.log(45), 0.5)), 2)))

    def to_ts(seconds) -> pd.Series:
        return (SIGNUP_START + pd.to_timedelta(np.asarray(seconds), unit="s")).strftime("%Y-%m-%d %H:%M:%S")

    events = pd.DataFrame({
        "event_id": np.arange(1, len(ev_user) + 1),
        "user_id": ev_user,
        "session_id": ev_session,
        "event_type": ev_type,
        "event_ts": to_ts(ev_sec),
    })
    orders_df = pd.DataFrame(orders, columns=["user_id", "session_id", "sec", "order_value"])
    orders_df.insert(0, "order_id", np.arange(1, len(orders_df) + 1))
    orders_df["order_ts"] = to_ts(orders_df["sec"])
    orders_df = orders_df.drop(columns="sec")
    return users, events, orders_df


def write(users: pd.DataFrame, events: pd.DataFrame, orders: pd.DataFrame, out_dir: Path = RAW_DIR) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    users.to_csv(out_dir / "users.csv", index=False)
    events.to_csv(out_dir / "events.csv", index=False)
    orders.to_csv(out_dir / "orders.csv", index=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--users", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    users, events, orders = simulate(args.users, args.seed)
    write(users, events, orders)
    print(f"Wrote {len(users):,} users, {len(events):,} events, {len(orders):,} orders to {RAW_DIR}")


if __name__ == "__main__":
    main()
