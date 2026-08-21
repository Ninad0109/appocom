import copy

def redact_value(value: str, mode: str) -> str:
    if mode == "PASS_THROUGH":
        return value
    if mode == "PASS_METADATA_ONLY":
        return "<REDACTED>"
    if mode == "REDACT_SENSITIVE_VALUES":
        if len(value) <= 4:
            return "*" * len(value)
        return "*" * (len(value) - 4) + value[-4:]
    return "<REDACTED>"

def redact_payload(payload: dict, pii_findings: list[dict], mode: str) -> tuple[dict, dict]:
    redacted_payload = copy.deepcopy(payload)
    pii_types = list(set(f["pii_type"] for f in pii_findings))
    
    if mode == "PASS_THROUGH" or not pii_findings:
        return redacted_payload, {
            "pii_detected": len(pii_findings) > 0,
            "pii_types": pii_types,
            "redacted": False,
            "mode": mode
        }
        
    def set_by_path(obj, path, value):
        if not path:
            return
        parts = path.replace("]", "").split("[")
        if len(parts) > 1:
            # Array index
            key, idx = parts[0], int(parts[1])
            parts = [key, idx]
        else:
            parts = path.split(".")
            
        current = obj
        for i, part in enumerate(parts[:-1]):
            if isinstance(current, dict):
                current = current.get(part, {})
            elif isinstance(current, list):
                current = current[int(part)]
                
        last_part = parts[-1]
        if isinstance(current, dict) and last_part in current:
            current[last_part] = redact_value(str(current[last_part]), mode)
        elif isinstance(current, list):
            current[int(last_part)] = redact_value(str(current[int(last_part)]), mode)

    # Note: To correctly redact partial strings in fields, we'd need more complex logic.
    # For simplicity in this edge agent, we replace the whole field if it contains PII.
    for finding in pii_findings:
        set_by_path(redacted_payload, finding["field"], finding["value"])

    return redacted_payload, {
        "pii_detected": True,
        "pii_types": pii_types,
        "redacted": True,
        "mode": mode
    }
