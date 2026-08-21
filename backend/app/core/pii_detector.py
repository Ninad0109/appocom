"""
PII Detector module for DPDP Privacy Sentinel platform.

Provides custom recognizers for Indian PII detection using Microsoft Presidio.
"""

import re
from typing import List, Dict, Any
from presidio_analyzer import (
    AnalyzerEngine,
    RecognizerResult,
    PatternRecognizer,
    Pattern,
    LocalRecognizer,
)
from presidio_analyzer.nlp_engine import NlpEngineProvider

SUPPORTED_ENTITIES = [
    "IN_AADHAAR",
    "IN_PAN",
    "IN_PHONE_NUMBER",
    "IN_IFSC",
    "IN_BANK_ACCOUNT",
    "IN_PASSPORT",
    "EMAIL_ADDRESS"  # Presidio built-in
]

# Verhoeff algorithm tables for Aadhaar validation
VERHOEFF_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0)
)

VERHOEFF_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8)
)

def validate_verhoeff(num: str) -> bool:
    """Validate a string of digits using the Verhoeff algorithm."""
    c = 0
    for i, p in enumerate(reversed(num)):
        c = VERHOEFF_D[c][VERHOEFF_P[i % 8][int(p)]]
    return c == 0

class AadhaarRecognizer(LocalRecognizer):
    """
    Recognizer for Indian Aadhaar Numbers.
    Uses Verhoeff checksum for validation.
    """
    def __init__(self):
        super().__init__(
            supported_entities=["IN_AADHAAR"],
            name="AadhaarRecognizer",
            supported_language="en",
        )
        self.pattern = re.compile(r'\b[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}\b')
        self.context_words = ["aadhaar", "uidai", "aadhar", "unique id", "identity"]

    def load(self) -> None:
        """No-op for loading."""
        pass

    def analyze(self, text: str, entities: List[str], nlp_artifacts: Any = None) -> List[RecognizerResult]:
        """Analyze text for Aadhaar numbers."""
        results = []
        if "IN_AADHAAR" not in entities:
            return results
            
        for match in self.pattern.finditer(text):
            aadhaar_str = match.group()
            digits_only = re.sub(r'[\s-]', '', aadhaar_str)
            
            # Base score
            score = 0.35
            
            # Verhoeff validation
            if len(digits_only) == 12 and validate_verhoeff(digits_only):
                score = 0.95
                
            results.append(
                RecognizerResult(
                    entity_type="IN_AADHAAR",
                    start=match.start(),
                    end=match.end(),
                    score=score,
                )
            )
        return results

def create_pii_analyzer() -> AnalyzerEngine:
    """
    Creates and returns a Presidio AnalyzerEngine configured with 
    Indian PII custom recognizers.
    """
    # Configure spaCy to use the smaller model (en_core_web_sm)
    # Our PII detection relies on custom pattern recognizers, not NER,
    # so the smaller model is sufficient and avoids 560MB download.
    nlp_config = {"nlp_engine_name": "spacy", "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]}
    provider = NlpEngineProvider(nlp_configuration=nlp_config)
    nlp_engine = provider.create_engine()
    analyzer = AnalyzerEngine(nlp_engine=nlp_engine)
    
    # 1. Aadhaar Recognizer
    analyzer.registry.add_recognizer(AadhaarRecognizer())
    
    # 2. PAN Recognizer
    pan_pattern = Pattern(
        name="pan_pattern",
        regex=r'\b[A-Z]{3}[PCHFATBLJG][A-Z]\d{4}[A-Z]\b',
        score=0.85
    )
    pan_recognizer = PatternRecognizer(
        supported_entity="IN_PAN",
        patterns=[pan_pattern],
        context=["pan", "income tax", "permanent account number", "nsdl"],
        supported_language="en"
    )
    analyzer.registry.add_recognizer(pan_recognizer)
    
    # 3. Phone Recognizer
    phone_pattern = Pattern(
        name="phone_pattern",
        regex=r'\b(?:\+91|91|0)?[\s-]?[6789]\d{9}\b',
        score=0.75
    )
    phone_recognizer = PatternRecognizer(
        supported_entity="IN_PHONE_NUMBER",
        patterns=[phone_pattern],
        context=["mobile", "phone", "contact", "call", "whatsapp", "sms"],
        supported_language="en"
    )
    analyzer.registry.add_recognizer(phone_recognizer)
    
    # 4. IFSC Recognizer
    ifsc_pattern = Pattern(
        name="ifsc_pattern",
        regex=r'\b[A-Z]{4}0[A-Z0-9]{6}\b',
        score=0.85
    )
    ifsc_recognizer = PatternRecognizer(
        supported_entity="IN_IFSC",
        patterns=[ifsc_pattern],
        context=["ifsc", "branch", "neft", "rtgs", "imps"],
        supported_language="en"
    )
    analyzer.registry.add_recognizer(ifsc_recognizer)
    
    # 5. Bank Account Recognizer
    bank_account_pattern = Pattern(
        name="bank_account_pattern",
        regex=r'\b\d{9,18}\b',
        score=0.40
    )
    bank_account_recognizer = PatternRecognizer(
        supported_entity="IN_BANK_ACCOUNT",
        patterns=[bank_account_pattern],
        context=["account", "a/c", "savings", "current", "bank account"],
        supported_language="en"
    )
    analyzer.registry.add_recognizer(bank_account_recognizer)
    
    # 6. Passport Recognizer
    passport_pattern = Pattern(
        name="passport_pattern",
        regex=r'\b[A-Z]\d{7}\b',
        score=0.60
    )
    passport_recognizer = PatternRecognizer(
        supported_entity="IN_PASSPORT",
        patterns=[passport_pattern],
        context=["passport", "travel document", "visa"],
        supported_language="en"
    )
    analyzer.registry.add_recognizer(passport_recognizer)
    
    # 7. Email Recognizer is already built-in
    return analyzer

def detect_pii(analyzer: AnalyzerEngine, text: str, threshold: float = 0.5) -> List[Dict[str, Any]]:
    """
    Scans text for PII entities using the provided analyzer engine.
    
    Args:
        analyzer: The AnalyzerEngine instance.
        text: The text to analyze.
        threshold: The minimum score threshold for a detection to be valid.
        
    Returns:
        List of dictionaries with entity_type, start, end, score, matched_text.
    """
    results = analyzer.analyze(text=text, entities=SUPPORTED_ENTITIES, language="en", score_threshold=threshold)
    
    # Convert RecognizerResult to dict
    output = []
    for r in results:
        output.append({
            "entity_type": r.entity_type,
            "start": r.start,
            "end": r.end,
            "score": r.score,
            "matched_text": text[r.start:r.end]
        })
        
    return output

def redact_text(text: str, pii_results: List[Dict[str, Any]]) -> str:
    """
    Replaces detected PII with masked versions based on entity type.
    
    Args:
        text: The original text.
        pii_results: The list of detected PII results from detect_pii.
        
    Returns:
        Redacted string.
    """
    # Sort results in reverse order of start index to avoid offset issues
    sorted_results = sorted(pii_results, key=lambda x: x["start"], reverse=True)
    
    redacted_text = text
    for res in sorted_results:
        start = res["start"]
        end = res["end"]
        entity_type = res["entity_type"]
        replacement = f"<{entity_type}>"
        
        redacted_text = redacted_text[:start] + replacement + redacted_text[end:]
        
    return redacted_text
