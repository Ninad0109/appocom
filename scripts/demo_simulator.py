#!/usr/bin/env python3
import argparse
import json
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta

def print_header(title):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60 + "\n")

def send_event(base_url, event_data, delay):
    url = f"{base_url}/api/v1/events/ingest"
    req = urllib.request.Request(
        url,
        data=json.dumps(event_data).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    
    print(f"Sending event: {event_data['event_type']} - Purpose: {event_data['purpose_id']}")
    print(f"Payload: {json.dumps(event_data['payload'])}")
    
    try:
        response = urllib.request.urlopen(req)
        resp_data = json.loads(response.read().decode('utf-8'))
        print(f"Response: {response.getcode()} - {resp_data}\n")
    except urllib.error.HTTPError as e:
        resp_data = e.read().decode('utf-8')
        print(f"Response: {e.code} - {resp_data}\n")
    except urllib.error.URLError as e:
        print(f"Failed to connect to backend: {e.reason}\n")
        return False
    
    if delay > 0:
        time.sleep(delay)
    return True

def run_pillar_1(base_url, delay):
    print_header("PILLAR 1: Data Minimization & Purpose Limitation")
    
    # Compliant 1: OTP Auth taking only phone number
    send_event(base_url, {
        "source_id": "auth_service",
        "event_type": "user_login",
        "purpose_id": "otp_authentication",
        "payload": {"phone": "9876543210"}
    }, delay)

    # Violating 1: OTP Auth collecting biometric data (unauthorized)
    send_event(base_url, {
        "source_id": "auth_service",
        "event_type": "user_login",
        "purpose_id": "otp_authentication",
        "payload": {"phone": "9876543210", "fingerprint_hash": "a8f9c1...33d"}
    }, delay)

    # Compliant 2: Service Delivery taking address
    send_event(base_url, {
        "source_id": "delivery_app",
        "event_type": "order_placed",
        "purpose_id": "service_delivery",
        "payload": {"order_id": "ORD123", "address": "123 Main St"}
    }, delay)

    # Violating 2: Service Delivery collecting financial data beyond scope
    send_event(base_url, {
        "source_id": "delivery_app",
        "event_type": "order_placed",
        "purpose_id": "service_delivery",
        "payload": {"order_id": "ORD123", "address": "123 Main St", "credit_score": 750, "income_bracket": "50k-100k"}
    }, delay)

    # Violating 3: Marketing Analytics collecting location data without consent
    send_event(base_url, {
        "source_id": "marketing_service",
        "event_type": "ad_click",
        "purpose_id": "marketing_analytics",
        "payload": {"campaign_id": "SUMMER_SALE", "click_id": "clk998", "gps_coordinates": "19.0760, 72.8777"}
    }, delay)

def run_pillar_2(base_url, delay):
    print_header("PILLAR 2: Unmasked PII & Leakage Detection")
    
    # Clean logs
    send_event(base_url, {
        "source_id": "api_gateway",
        "event_type": "request_log",
        "purpose_id": "system_monitoring",
        "payload": {"log_message": "User login successful for user_id=U12345"}
    }, delay)

    # Unmasked Aadhaar
    send_event(base_url, {
        "source_id": "identity_service",
        "event_type": "verification_log",
        "purpose_id": "system_monitoring",
        "payload": {"log_message": "User aadhaar=223456789012 logged in"}
    }, delay)

    # Unmasked PAN
    send_event(base_url, {
        "source_id": "payment_gateway",
        "event_type": "transaction_log",
        "purpose_id": "system_monitoring",
        "payload": {"log_message": "Payment for PAN ABCDE1234F"}
    }, delay)

    # Unmasked Phone
    send_event(base_url, {
        "source_id": "notification_service",
        "event_type": "sms_log",
        "purpose_id": "system_monitoring",
        "payload": {"log_message": "OTP sent to 9876543210"}
    }, delay)

    # Unmasked Email
    send_event(base_url, {
        "source_id": "notification_service",
        "event_type": "email_log",
        "purpose_id": "system_monitoring",
        "payload": {"log_message": "Notification sent to raj@example.com"}
    }, delay)

    # Mixed PII in error logs
    send_event(base_url, {
        "source_id": "order_service",
        "event_type": "error_log",
        "purpose_id": "system_monitoring",
        "payload": {"log_message": "Error processing order for user email=test@test.com phone=8765432109"}
    }, delay)

def run_pillar_3(base_url, delay):
    print_header("PILLAR 3: Retention & Erasure Audit")

    now_ts = datetime.now(timezone.utc)
    old_ts = (now_ts - timedelta(days=400)).isoformat()
    recent_ts = (now_ts - timedelta(days=10)).isoformat()
    
    # Records past retention period
    send_event(base_url, {
        "source_id": "db_auditor",
        "event_type": "retention_check",
        "purpose_id": "compliance_audit",
        "payload": {
            "table": "user_profiles",
            "record_id": "usr_999",
            "created_at": old_ts,
            "max_retention_days": 365,
            "status": "active"
        }
    }, delay)

    # Erasure check failed
    send_event(base_url, {
        "source_id": "db_auditor",
        "event_type": "erasure_check",
        "purpose_id": "compliance_audit",
        "payload": {
            "erasure_request_id": "REQ-001",
            "user_id": "usr_102",
            "status": "pending_overdue",
            "days_since_request": 45,
            "sla_days": 30
        }
    }, delay)

    # Missing retention labels
    send_event(base_url, {
        "source_id": "db_auditor",
        "event_type": "retention_check",
        "purpose_id": "compliance_audit",
        "payload": {
            "table": "temporary_uploads",
            "record_id": "tmp_555",
            "retention_label": None,
            "created_at": recent_ts
        }
    }, delay)

    # Compliant retention check
    send_event(base_url, {
        "source_id": "db_auditor",
        "event_type": "retention_check",
        "purpose_id": "compliance_audit",
        "payload": {
            "table": "user_profiles",
            "record_id": "usr_777",
            "created_at": recent_ts,
            "max_retention_days": 365,
            "status": "active"
        }
    }, delay)


def fetch_stats(base_url):
    print_header("DASHBOARD STATS")
    url = f"{base_url}/api/v1/dashboard/stats"
    try:
        req = urllib.request.Request(url)
        response = urllib.request.urlopen(req)
        stats = json.loads(response.read().decode('utf-8'))
        print(json.dumps(stats, indent=2))
    except urllib.error.URLError as e:
        print(f"Failed to fetch stats: {e}")


def main():
    parser = argparse.ArgumentParser(description="DPDP Compliance Simulator")
    parser.add_argument("--pillar", choices=["1", "2", "3", "all"], default="all", help="Which pillar to run")
    parser.add_argument("--base-url", default="http://localhost:8000", help="Backend base URL")
    parser.add_argument("--fast", action="store_true", help="Run without delays")
    
    args = parser.parse_args()
    delay = 0 if args.fast else 1.5

    print(f"Starting DPDP Compliance Simulator (Pillar: {args.pillar}, URL: {args.base_url}, Delay: {delay}s)")

    if args.pillar in ["1", "all"]:
        run_pillar_1(args.base_url, delay)
    if args.pillar in ["2", "all"]:
        run_pillar_2(args.base_url, delay)
    if args.pillar in ["3", "all"]:
        run_pillar_3(args.base_url, delay)

    if not args.fast:
        print("Waiting 2 seconds for processing...")
        time.sleep(2)
        
    fetch_stats(args.base_url)

if __name__ == "__main__":
    main()
