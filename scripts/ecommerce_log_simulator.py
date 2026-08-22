#!/usr/bin/env python3
"""
MERN Ecommerce Log Simulator — Continuous realistic log stream
Generates logs that mirror a real MERN-Ecommerce app (https://github.com/AnantDuhan/MERN-Ecommerce)
and sends them through the Raspberry Pi Edge Gateway for live PII masking demo.

Usage:
  python3 scripts/ecommerce_log_simulator.py --gateway http://10.119.232.181:8080
  python3 scripts/ecommerce_log_simulator.py --gateway http://10.119.232.181:8080 --interval 3
  python3 scripts/ecommerce_log_simulator.py --backend http://localhost:8000  # skip gateway
"""

import argparse
import json
import random
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

# ── Realistic Indian user data pool ──────────────────────────────────────────

USERS = [
    {"name": "Aarav Sharma", "email": "aarav.sharma@gmail.com", "phone": "9876543210", "aadhaar": "223456789012", "pan": "ABCPS1234K", "whatsapp": "+919876543210"},
    {"name": "Priya Patel", "email": "priya.patel@yahoo.co.in", "phone": "8765432109", "aadhaar": "334567890123", "pan": "BNCPP5678L", "whatsapp": "+918765432109"},
    {"name": "Rahul Verma", "email": "rahul.verma@outlook.com", "phone": "7654321098", "aadhaar": "445678901234", "pan": "CDRPV9012M", "whatsapp": "+917654321098"},
    {"name": "Ananya Singh", "email": "ananya.s@hotmail.com", "phone": "9988776655", "aadhaar": "556789012345", "pan": "DELAS3456N", "whatsapp": "+919988776655"},
    {"name": "Ninad Duhan", "email": "ninad.duhan@mit.edu", "phone": "9123456780", "aadhaar": "667890123456", "pan": "EFGND7890P", "whatsapp": "+919123456780"},
]

ADDRESSES = [
    "42 MG Road, Bengaluru, Karnataka 560001",
    "15 Connaught Place, New Delhi 110001",
    "88 Marine Drive, Mumbai, Maharashtra 400002",
    "7 Park Street, Kolkata, West Bengal 700016",
    "23 Anna Salai, Chennai, Tamil Nadu 600002",
]

PRODUCTS = [
    {"name": "iPhone 15 Pro Max", "price": 159900, "id": "PROD-001"},
    {"name": "Samsung Galaxy S24 Ultra", "price": 134999, "id": "PROD-002"},
    {"name": "OnePlus 12 5G", "price": 64999, "id": "PROD-003"},
    {"name": "Sony WH-1000XM5", "price": 29990, "id": "PROD-004"},
    {"name": "MacBook Air M3", "price": 114900, "id": "PROD-005"},
    {"name": "boAt Airdopes 441", "price": 1299, "id": "PROD-006"},
]

SERVICES = [
    "auth-service",
    "order-service",
    "payment-service",
    "user-profile-service",
    "notification-service",
    "admin-service",
    "shipping-service",
    "review-service",
]

# ── Log event generators (mirroring MERN-Ecommerce codebase) ─────────────────

def gen_user_registration():
    u = random.choice(USERS)
    return {
        "source_id": "auth-service",
        "event_type": "user_registration",
        "purpose_id": "service_delivery",
        "payload": {
            "log_message": f"✅ New user registered: name={u['name']} email={u['email']} phone={u['phone']} whatsapp={u['whatsapp']}",
            "level": "info",
            "service": "auth-service",
            "action": "register",
            "user_email": u["email"],
        }
    }

def gen_login_attempt():
    u = random.choice(USERS)
    success = random.random() > 0.2
    return {
        "source_id": "auth-service",
        "event_type": "user_login",
        "purpose_id": "otp_authentication",
        "payload": {
            "log_message": f"{'✅ Login successful' if success else '❌ Login failed'}: email={u['email']} IP=192.168.{random.randint(1,255)}.{random.randint(1,255)}",
            "level": "info" if success else "warn",
            "service": "auth-service",
            "action": "login",
        }
    }

def gen_password_reset():
    u = random.choice(USERS)
    return {
        "source_id": "auth-service",
        "event_type": "password_reset",
        "purpose_id": "service_delivery",
        "payload": {
            "log_message": f"🔑 Password reset requested for email={u['email']} phone={u['phone']} — reset token generated, expires in 15 min",
            "level": "info",
            "service": "auth-service",
            "action": "password_reset",
        }
    }

def gen_order_creation():
    u = random.choice(USERS)
    p = random.choice(PRODUCTS)
    addr = random.choice(ADDRESSES)
    return {
        "source_id": "order-service",
        "event_type": "order_created",
        "purpose_id": "service_delivery",
        "payload": {
            "log_message": f"🛒 Order created: user={u['email']} product={p['name']} amount=₹{p['price']} phone={u['phone']} shipping_address={addr}",
            "level": "info",
            "service": "order-service",
            "action": "create_order",
            "order_id": f"ORD-{random.randint(10000,99999)}",
            "amount": p["price"],
        }
    }

def gen_payment_processing():
    u = random.choice(USERS)
    return {
        "source_id": "payment-service",
        "event_type": "payment_processed",
        "purpose_id": "service_delivery",
        "payload": {
            "log_message": f"💳 Stripe payment processed: user={u['email']} PAN={u['pan']} amount=₹{random.randint(500,150000)} txn=txn_{random.randint(100000,999999)}",
            "level": "info",
            "service": "payment-service",
            "action": "process_payment",
        }
    }

def gen_profile_update():
    u = random.choice(USERS)
    return {
        "source_id": "user-profile-service",
        "event_type": "profile_update",
        "purpose_id": "service_delivery",
        "payload": {
            "log_message": f"✏️ Profile updated: user={u['email']} name={u['name']} whatsapp={u['whatsapp']} avatar=s3://avatars/{u['name'].lower().replace(' ','_')}.jpg",
            "level": "info",
            "service": "user-profile-service",
            "action": "update_profile",
        }
    }

def gen_email_notification():
    u = random.choice(USERS)
    templates = [
        f"📧 Order confirmation email sent via SES to {u['email']} for order ORD-{random.randint(10000,99999)}",
        f"📧 Shipping notification sent to {u['email']} — tracking ID: SHIP{random.randint(100000,999999)}",
        f"📧 Password reset email sent to {u['email']} — user phone on file: {u['phone']}",
        f"📧 Welcome email sent to {u['email']} — user registered with name={u['name']}",
    ]
    return {
        "source_id": "notification-service",
        "event_type": "email_sent",
        "purpose_id": "service_delivery",
        "payload": {
            "log_message": random.choice(templates),
            "level": "info",
            "service": "notification-service",
            "action": "send_email",
        }
    }

def gen_admin_user_lookup():
    u = random.choice(USERS)
    return {
        "source_id": "admin-service",
        "event_type": "admin_user_lookup",
        "purpose_id": "system_monitoring",
        "payload": {
            "log_message": f"👤 Admin fetched user profile: email={u['email']} aadhaar={u['aadhaar']} phone={u['phone']} role=user — triggered from admin dashboard",
            "level": "info",
            "service": "admin-service",
            "action": "get_user",
        }
    }

def gen_review_submission():
    u = random.choice(USERS)
    p = random.choice(PRODUCTS)
    return {
        "source_id": "review-service",
        "event_type": "review_submitted",
        "purpose_id": "marketing_analytics",
        "payload": {
            "log_message": f"⭐ Review submitted: user={u['email']} product={p['name']} rating={random.randint(1,5)} — user phone={u['phone']} stored for follow-up",
            "level": "info",
            "service": "review-service",
            "action": "submit_review",
        }
    }

def gen_shipping_update():
    u = random.choice(USERS)
    addr = random.choice(ADDRESSES)
    statuses = ["Shipped", "In Transit", "Out for Delivery", "Delivered"]
    return {
        "source_id": "shipping-service",
        "event_type": "shipping_update",
        "purpose_id": "service_delivery",
        "payload": {
            "log_message": f"📦 Order status: {random.choice(statuses)} — recipient={u['name']} phone={u['phone']} address={addr}",
            "level": "info",
            "service": "shipping-service",
            "action": "update_shipping",
        }
    }

def gen_error_log():
    u = random.choice(USERS)
    errors = [
        f"⚠️ NullPointerException: processing user {u['email']} order — stack: at OrderController.createOrder(OrderController.java:142)",
        f"⚠️ Error: Payment failed for user phone={u['phone']} email={u['email']} — Stripe error: card_declined",
        f"⚠️ MongoError: E11000 duplicate key for email={u['email']} — registration retry detected",
        f"⚠️ Timeout: SES email to {u['email']} failed after 30s — user aadhaar={u['aadhaar']} on file",
    ]
    return {
        "source_id": random.choice(["order-service", "payment-service", "auth-service"]),
        "event_type": "error_log",
        "purpose_id": "system_monitoring",
        "payload": {
            "log_message": random.choice(errors),
            "level": "error",
            "service": random.choice(SERVICES),
            "action": "error",
        }
    }

def gen_clean_log():
    """A clean log without any PII — for compliance score balance."""
    msgs = [
        "✅ Health check passed: all services operational",
        f"📊 Metrics collected: CPU={random.randint(10,90)}% MEM={random.randint(30,80)}% DISK={random.randint(20,60)}%",
        f"🔄 Cache refreshed: {random.randint(100,5000)} products updated in Redis",
        f"✅ Database backup completed: {random.randint(10,200)}MB in {random.randint(2,30)}s",
        f"📈 API request processed: GET /api/v1/products — {random.randint(50,300)}ms",
    ]
    return {
        "source_id": random.choice(SERVICES),
        "event_type": "system_log",
        "purpose_id": "system_monitoring",
        "payload": {
            "log_message": random.choice(msgs),
            "level": "info",
            "service": "system",
            "action": "healthcheck",
        }
    }


# Weighted generator pool (PII-heavy logs more likely for demo impact)
EVENT_GENERATORS = [
    (gen_user_registration, 10),
    (gen_login_attempt, 12),
    (gen_password_reset, 5),
    (gen_order_creation, 15),
    (gen_payment_processing, 10),
    (gen_profile_update, 8),
    (gen_email_notification, 10),
    (gen_admin_user_lookup, 8),
    (gen_review_submission, 5),
    (gen_shipping_update, 8),
    (gen_error_log, 7),
    (gen_clean_log, 12),  # ~10% clean for score balance
]

def pick_event():
    total = sum(w for _, w in EVENT_GENERATORS)
    r = random.randint(1, total)
    cumulative = 0
    for gen, weight in EVENT_GENERATORS:
        cumulative += weight
        if r <= cumulative:
            return gen()
    return EVENT_GENERATORS[0][0]()


def send_event(target_url, event_data):
    url = f"{target_url.rstrip('/')}"
    req = urllib.request.Request(
        url,
        data=json.dumps(event_data).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    
    ts = datetime.now().strftime("%H:%M:%S")
    src = event_data["source_id"]
    evt = event_data["event_type"]
    msg = event_data["payload"].get("log_message", "")[:80]
    
    try:
        response = urllib.request.urlopen(req, timeout=5)
        resp_data = json.loads(response.read().decode('utf-8'))
        redactions = resp_data.get("redactions", "?")
        print(f"[{ts}] ✅ {src}/{evt} → {redactions} redaction(s) | {msg}...")
        return True
    except urllib.error.HTTPError as e:
        print(f"[{ts}] ❌ HTTP {e.code}: {src}/{evt}")
        return True
    except urllib.error.URLError as e:
        print(f"[{ts}] 🔌 Connection failed: {e.reason}")
        return False
    except Exception as e:
        print(f"[{ts}] ⚠️  Error: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="MERN Ecommerce Log Simulator")
    parser.add_argument("--gateway", default="http://10.119.232.181:8080/collect",
                       help="Pi Edge Gateway URL (default: http://10.119.232.181:8080/collect)")
    parser.add_argument("--backend", default=None,
                       help="Direct backend URL (bypasses gateway)")
    parser.add_argument("--interval", type=float, default=2.0,
                       help="Seconds between events (default: 2.0)")
    parser.add_argument("--count", type=int, default=0,
                       help="Number of events (0=infinite, default: 0)")
    parser.add_argument("--burst", type=int, default=1,
                       help="Events per interval (default: 1)")
    args = parser.parse_args()

    target = args.backend or args.gateway
    if args.backend:
        target = f"{args.backend.rstrip('/')}/api/v1/events/ingest"
    
    print("=" * 70)
    print("  🛒 MERN-Ecommerce Log Simulator")
    print(f"  Target: {target}")
    print(f"  Interval: {args.interval}s | Burst: {args.burst} | Count: {'∞' if args.count == 0 else args.count}")
    print("  Mode: PERSISTENT (auto-reconnects on failure)")
    print("=" * 70)
    print()

    sent = 0
    failures = 0
    backoff = args.interval

    try:
        while args.count == 0 or sent < args.count:
            for _ in range(args.burst):
                event = pick_event()
                success = send_event(target, event)
                if success:
                    sent += 1
                    failures = 0
                    backoff = args.interval  # reset backoff on success
                else:
                    failures += 1
                    # Backoff: wait longer on repeated failures (max 30s)
                    backoff = min(backoff * 1.5, 30.0)
                    ts = time.strftime("%H:%M:%S")
                    print(f"[{ts}] 🔄 Retrying in {backoff:.1f}s... (failures: {failures}, sent so far: {sent})")
            
            time.sleep(backoff)
    except KeyboardInterrupt:
        print(f"\n\n🛑 Stopped. Total events sent: {sent}")


if __name__ == "__main__":
    main()

