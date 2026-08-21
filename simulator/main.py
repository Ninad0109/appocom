import argparse
import time
import json
import httpx
from datetime import datetime
from simulator.scenarios import otp_service, payment_gateway, user_deletion

# ANSI colors
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_colored(text, color):
    print(f"{color}{text}{Colors.ENDC}")

def get_icon(event):
    if event.get("event_type") == "error_log":
        return "🚨"
    if "aadhaar" in str(event).lower() or "pan" in str(event).lower():
        return "🚨"
    if event.get("event_type") in ["retention_check", "erasure_check"]:
        return "🚨"
    if event.get("service_name") == "otp_service" and "email" in event.get("payload", {}):
        return "🚨"
    return "✅"

def run_scenario(name, module, count, url, interval):
    print_colored(f"\nRunning scenario: {name} (Count: {count})", Colors.HEADER)
    events = module.generate_events(count)
    sent_count = 0
    success_count = 0
    fail_count = 0
    
    with httpx.Client() as client:
        for event in events:
            icon = get_icon(event)
            event_type = event.get("event_type", "unknown")
            service = event.get("service_name", "unknown")
            
            print(f"\n{Colors.OKBLUE}🚀 Sending event...{Colors.ENDC}")
            print(f"{icon} {service} | {event_type}")
            print(f"{Colors.OKCYAN}{json.dumps(event, indent=2)}{Colors.ENDC}")
            
            try:
                response = client.post(f"{url}/api/v1/events/ingest", json=event)
                if response.status_code in [200, 201, 202]:
                    print_colored(f"Response: {response.status_code} OK", Colors.OKGREEN)
                    success_count += 1
                else:
                    print_colored(f"Response: {response.status_code} {response.text}", Colors.FAIL)
                    fail_count += 1
            except Exception as e:
                print_colored(f"Error sending event: {e}", Colors.FAIL)
                fail_count += 1
                
            sent_count += 1
            if sent_count < len(events):
                time.sleep(interval)
                
    return {"sent": sent_count, "success": success_count, "fail": fail_count}

def main():
    parser = argparse.ArgumentParser(description="DPDP Privacy Sentinel Simulator")
    parser.add_argument("-s", "--scenario", type=str, choices=["otp", "payment", "deletion", "all"], default="all", help="Scenario to run")
    parser.add_argument("-c", "--count", type=int, default=10, help="Number of events per scenario")
    parser.add_argument("-i", "--interval", type=float, default=1.0, help="Seconds between events")
    parser.add_argument("--url", type=str, default="http://localhost:8000", help="Backend URL")
    parser.add_argument("--continuous", action="store_true", help="Run continuously")
    
    args = parser.parse_args()
    
    scenarios = {
        "otp": otp_service,
        "payment": payment_gateway,
        "deletion": user_deletion
    }
    
    scenarios_to_run = scenarios if args.scenario == "all" else {args.scenario: scenarios[args.scenario]}
    
    try:
        while True:
            results = {}
            for name, module in scenarios_to_run.items():
                results[name] = run_scenario(name, module, args.count, args.url, args.interval)
            
            print_colored("\n" + "="*50, Colors.BOLD)
            print_colored("SIMULATION SUMMARY", Colors.BOLD)
            print_colored("="*50, Colors.BOLD)
            
            total_sent = 0
            for name, res in results.items():
                print(f"{name.ljust(15)} | Sent: {res['sent']:<4} | Success: {Colors.OKGREEN}{res['success']:<4}{Colors.ENDC} | Fail: {Colors.FAIL}{res['fail']:<4}{Colors.ENDC}")
                total_sent += res['sent']
                
            print_colored("="*50, Colors.BOLD)
            print_colored(f"Total events generated: {total_sent}", Colors.BOLD)
            print_colored("="*50 + "\n", Colors.BOLD)
            
            if not args.continuous:
                break
            print_colored("Waiting 5 seconds before next iteration...", Colors.WARNING)
            time.sleep(5)
            
    except KeyboardInterrupt:
        print_colored("\nSimulation stopped by user.", Colors.WARNING)

if __name__ == "__main__":
    main()
