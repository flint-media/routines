#!/usr/bin/env python3
"""Collect the billing facts of one Stripe account, as JSON on stdout. GET requests only.

In the cloud the proxy adds the key (a restricted, read-only key) and the script sends none; on a
workstation it comes from STRIPE_KEY, and is never printed.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

STRIPE_API = "https://api.stripe.com/v1/"
# From 2025 on, invoice.subscription moves under invoice.parent: pinned to the version this script reads.
STRIPE_VERSION = "2022-08-01"
MOVES_DAYS, MONEY_DAYS = 7, 31
ENDED = {"canceled", "incomplete_expired"}
UNPAID = {"past_due", "unpaid", "incomplete"}
PARIS = ZoneInfo("Europe/Paris")


class FetchError(Exception):
    pass


def get_json(url, headers):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        try:
            error = json.load(e).get("error")
        except ValueError:
            error = None
        message = error.get("message") if isinstance(error, dict) else error
        raise FetchError(f"GET {url.split('?')[0]}: HTTP {e.code} {message or ''}".strip()) from None
    except (urllib.error.URLError, TimeoutError) as e:
        raise FetchError(f"GET {url.split('?')[0]}: {e}") from None


class Stripe:
    def __init__(self, key):
        self.headers = {"Stripe-Version": STRIPE_VERSION}
        if key:
            self.headers["Authorization"] = f"Bearer {key}"

    def get(self, path, params=None):
        query = "?" + urllib.parse.urlencode(params, doseq=True) if params else ""
        return get_json(STRIPE_API + path + query, self.headers)

    def all(self, path, params=None):
        items, after = [], None
        while True:
            page = self.get(path, {**(params or {}), "limit": 100, **({"starting_after": after} if after else {})})
            items += page["data"]
            if not page["has_more"]:
                return items
            after = page["data"][-1]["id"]


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="minutes") if ts else None


def paris_day(ts):
    return datetime.fromtimestamp(ts, PARIS).date().isoformat()


def euros(items, field="amount"):
    totals = Counter()
    for item in items:
        totals[item["currency"]] += item[field]
    return {currency: cents / 100 for currency, cents in totals.items()}


def customer_id(customer):
    return customer["id"] if isinstance(customer, dict) else customer


def customer_label(customer):
    if not isinstance(customer, dict):
        return {"id": customer}
    return {"id": customer["id"], "name": customer.get("name"), "email": customer.get("email")}


def product(subscription, products):
    items = subscription["items"]["data"]
    if not items:
        return None
    price = items[0]["price"]
    return {"name": products.get(customer_id(price["product"]), price["product"]),
            "amount": (price.get("unit_amount") or 0) * (items[0].get("quantity") or 1) / 100}


def twelve_months(until):
    month = datetime.fromtimestamp(until, PARIS).date().replace(day=1)
    months = [month]
    for _ in range(11):
        month = (month - timedelta(days=1)).replace(day=1)
        months.insert(0, month)
    return [m.strftime("%Y-%m") for m in months], int(datetime.combine(months[0], datetime.min.time(), PARIS).timestamp())


def money(stripe, since, until):
    """The money of the last twelve months, month by month, and of the window in detail. A failed charge is one
    attempt: failures are counted by payment (its invoice, or its payment intent), each with what became of it:
    paid since, still due (Stripe still chases it), or given up (uncollectible, void, or open but no longer chased)."""
    window = {"created[gte]": since, "created[lt]": until}
    months, year_start = twelve_months(until)
    year = stripe.all("charges", {"created[gte]": min(year_start, since), "created[lt]": until})
    monthly = dict.fromkeys(months, 0)
    for c in year:
        month = datetime.fromtimestamp(c["created"], PARIS).strftime("%Y-%m")
        if c["status"] == "succeeded" and month in monthly:
            monthly[month] += c["amount"] - c.get("amount_refunded", 0)
    charges = [c for c in year if c["created"] >= since]
    succeeded = [c for c in charges if c["status"] == "succeeded"]
    attempts = defaultdict(list)
    for c in charges:
        if c["status"] == "failed":
            attempts[c.get("invoice") or c.get("payment_intent") or c["id"]].append(c)

    failed = {"recovered": [], "still_due": [], "given_up": []}
    for key, tries in attempts.items():
        last = max(tries, key=lambda c: c["created"])
        payment = {"amount": last["amount"], "currency": last["currency"], "day": paris_day(last["created"]),
                   "customer": last.get("customer"), "attempts": len(tries),
                   "reason": (last.get("outcome") or {}).get("reason") or last.get("failure_code")}
        if key.startswith("in_"):
            invoice = stripe.get(f"invoices/{key}")
            payment["invoice"] = key
            if invoice["status"] == "paid":
                outcome = "recovered"
            elif invoice["status"] == "open" and invoice.get("auto_advance"):
                outcome, payment["amount"] = "still_due", invoice["amount_remaining"]
            else:
                outcome = "given_up"
        else:
            paid = key.startswith("pi_") and stripe.get(f"payment_intents/{key}")["status"] == "succeeded"
            payment["payment_intent"] = key
            outcome = "recovered" if paid else "still_due"
        failed[outcome].append(payment)

    first, last_day = datetime.fromtimestamp(since, PARIS).date(), datetime.fromtimestamp(until, PARIS).date()
    daily = {(first + timedelta(days=n)).isoformat(): dict.fromkeys(("encaissé", "échec rattrapé", "échec encore dû", "échec abandonné"), 0)
             for n in range((last_day - first).days + 1)}
    for c in succeeded:
        daily[paris_day(c["created"])]["encaissé"] += c["amount"]
    for outcome, label in (("recovered", "échec rattrapé"), ("still_due", "échec encore dû"), ("given_up", "échec abandonné")):
        for payment in failed[outcome]:
            daily[payment["day"]][label] += payment["amount"]

    refunds = stripe.all("refunds", {**window, "expand[]": "data.charge.customer"})
    return {
        "succeeded": {"count": len(succeeded), "amount": euros(succeeded)},
        "failed": {
            "recovered": {"count": len(failed["recovered"]), "amount": euros(failed["recovered"])},
            "still_due": {"count": len(failed["still_due"]), "amount": euros(failed["still_due"]),
                          "items": [{**p, "amount": p["amount"] / 100} for p in failed["still_due"]]},
            "given_up": {"count": len(failed["given_up"]), "amount": euros(failed["given_up"])},
        },
        "refunded": {"count": len(refunds), "amount": euros(refunds), "items": [
            {"amount": r["amount"] / 100, "currency": r["currency"], "created": iso(r["created"]), "reason": r.get("reason"),
             "customer": customer_label(r["charge"]["customer"]) if isinstance(r["charge"], dict) else None}
            for r in refunds]},
        "daily_eur": {day: {label: cents / 100 for label, cents in kinds.items()} for day, kinds in daily.items()},
        "monthly_eur": {month: cents / 100 for month, cents in monthly.items()},
    }


def unpaid(stripe, subscription, products):
    invoices = stripe.all("invoices", {"subscription": subscription["id"], "status": "open"})
    latest = subscription.get("latest_invoice") if isinstance(subscription.get("latest_invoice"), dict) else {}
    return {
        "subscription": subscription["id"], "status": subscription["status"],
        "customer": customer_label(subscription["customer"]), "product": product(subscription, products),
        "unpaid_since": iso(min(i["created"] for i in invoices)) if invoices else None,
        "amount_due": euros(invoices, "amount_remaining"),
        "attempts": latest.get("attempt_count"), "next_attempt": iso(latest.get("next_payment_attempt")),
        "cancel_at": iso(subscription.get("cancel_at")),
    }


def move(subscription, products):
    return {
        "subscription": subscription["id"], "status": subscription["status"],
        "customer": customer_label(subscription["customer"]), "product": product(subscription, products),
        "created": iso(subscription["created"]), "ended_at": iso(subscription.get("ended_at")),
        "trial_end": iso(subscription.get("trial_end")),
        "cancellation_reason": (subscription.get("cancellation_details") or {}).get("reason"),
    }


def dormant_invoices(stripe, live, ended_this_week, since):
    """Open invoices nobody chases any more: the old stock as a total, and those that joined it this week."""
    stock = [i for i in stripe.all("invoices", {"status": "open", "expand[]": "data.customer"})
             if not (i.get("subscription") in live and i.get("auto_advance"))]
    new = [i for i in stock if i["created"] >= since or i.get("subscription") in ended_this_week]
    return {
        "stock": {"count": len(stock), "customers": len({customer_id(i["customer"]) for i in stock}),
                  "amount": euros(stock, "amount_remaining")},
        "new": [{"invoice": i["id"], "created": iso(i["created"]), "amount": i["amount_remaining"] / 100,
                 "currency": i["currency"], "customer": customer_label(i["customer"]), "subscription": i.get("subscription")}
                for i in new],
    }


def account(stripe, since, until, money_since):
    products = {p["id"]: p["name"] for p in stripe.all("products")}
    subscriptions = stripe.all("subscriptions", {"status": "all", "expand[]": ["data.customer", "data.latest_invoice"]})
    live = [s for s in subscriptions if s["status"] not in ENDED]
    ended = [s for s in subscriptions if s.get("ended_at") and since <= s["ended_at"] < until]
    return {
        "money": money(stripe, money_since, until),
        "subscriptions_by_status": dict(Counter(s["status"] for s in live)),
        "unpaid": [unpaid(stripe, s, products) for s in live if s["status"] in UNPAID],
        "moves": {
            "created": [move(s, products) for s in subscriptions if since <= s["created"] < until],
            "ended": [move(s, products) for s in ended],
            "trialing": [move(s, products) for s in live if s["status"] == "trialing"],
        },
        "dormant_open_invoices": dormant_invoices(stripe, {s["id"] for s in live}, {s["id"] for s in ended}, since),
        "disputes": [
            {"id": d["id"], "amount": d["amount"] / 100, "currency": d["currency"], "reason": d["reason"],
             "status": d["status"], "created": iso(d["created"]),
             "evidence_due_by": iso((d.get("evidence_details") or {}).get("due_by"))}
            for d in stripe.all("disputes", {"created[gte]": since})],
        "sales": sales(stripe, since, until),
    }


def sales(stripe, since, until):
    """The week's paid Checkout sessions, by mode (one payment, or a subscription)."""
    paid = [s for s in stripe.all("checkout/sessions", {"created[gte]": since, "created[lt]": until}) if s["status"] == "complete"]
    return {"count": len(paid), "by_mode": dict(Counter(s["mode"] for s in paid)),
            "amount": euros([{"currency": s["currency"], "amount": s["amount_total"] or 0} for s in paid])}


def main(argv=None):
    parser = argparse.ArgumentParser(description=f"Les faits de facturation d'un compte Stripe, en JSON : l'encaissé des "
                                                 f"12 derniers mois, l'argent sur {MONEY_DAYS} jours, les mouvements sur "
                                                 f"{MOVES_DAYS}. GET seulement.")
    parser.add_argument("--until", help="la fin des fenêtres, ISO 8601 en UTC (défaut : maintenant), pour rejouer un passage")
    args = parser.parse_args(argv)
    until = datetime.fromisoformat(args.until) if args.until else datetime.now(timezone.utc)
    until = until if until.tzinfo else until.replace(tzinfo=timezone.utc)
    since, money_since = until - timedelta(days=MOVES_DAYS), until - timedelta(days=MONEY_DAYS)

    report = {"window": {"moves_since": since.isoformat(timespec="minutes"), "money_since": money_since.isoformat(timespec="minutes"),
                         "until": until.isoformat(timespec="minutes")}}
    try:
        report.update(account(Stripe(os.environ.get("STRIPE_KEY")), int(since.timestamp()), int(until.timestamp()),
                              int(money_since.timestamp())))
    except FetchError as e:
        report["error"] = str(e)
    json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 1 if "error" in report else 0


if __name__ == "__main__":
    sys.exit(main())
