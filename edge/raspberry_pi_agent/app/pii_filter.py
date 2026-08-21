import re

PATTERNS = {
    "EMAIL": r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+",
    "PHONE": r"(?:\+91|91|0)?[6-9]\d{9}",
    "PAN": r"[A-Z]{3}[PCHFATBLJG][A-Z]\d{4}[A-Z]",
    "AADHAAR": r"[2-9]\d{3}\s?\d{4}\s?\d{4}",
    "IFSC": r"[A-Z]{4}0[A-Z0-9]{6}"
}

SUSPICIOUS_FIELDS = ["phone", "email", "aadhaar", "pan", "mobile", "contact"]

def detect_pii(text: str) -> list[dict]:
    findings = []
    if not isinstance(text, str):
        return findings
        
    for pii_type, pattern in PATTERNS.items():
        for match in re.finditer(pattern, text):
            findings.append({
                "pii_type": pii_type,
                "value": match.group(0),
                "start": match.start(),
                "end": match.end()
            })
    return findings

def detect_pii_in_payload(payload: dict) -> list[dict]:
    findings = []
    
    def traverse(obj, path=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                current_path = f"{path}.{k}" if path else k
                k_lower = k.lower()
                
                # field name check
                if any(x in k_lower for x in SUSPICIOUS_FIELDS):
                    if isinstance(v, (str, int, float)):
                        findings.append({
                            "pii_type": "SUSPICIOUS_FIELD",
                            "field": current_path,
                            "value": str(v),
                            "start": 0,
                            "end": len(str(v))
                        })
                
                traverse(v, current_path)
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                current_path = f"{path}[{i}]"
                traverse(v, current_path)
        elif isinstance(obj, str):
            text_findings = detect_pii(obj)
            for f in text_findings:
                f["field"] = path
                findings.append(f)
                
    traverse(payload)
    return findings
