"""DPDP Act Knowledge Base for RAG."""

DPDP_KNOWLEDGE_CHUNKS = [
    {
        "section": "Section 4",
        "title": "Processing of Personal Data",
        "content": "A Data Fiduciary may process the personal data of a Data Principal only for a lawful purpose for which the Data Principal has given her consent or for certain legitimate uses.",
        "keywords": ["consent", "lawful purpose", "processing", "personal data", "legitimate uses"]
    },
    {
        "section": "Section 5",
        "title": "Notice",
        "content": "Every request for consent shall be accompanied or preceded by a notice given by the Data Fiduciary to the Data Principal, informing her about the personal data to be collected and the purpose for which such personal data is to be processed.",
        "keywords": ["notice", "consent request", "inform", "purpose", "collect"]
    },
    {
        "section": "Section 6",
        "title": "Purpose Limitation",
        "content": "Consent given by the Data Principal must be free, specific, informed, unconditional and unambiguous with a clear affirmative action. Personal data shall not be used for purposes other than what was consented to.",
        "keywords": ["purpose limitation", "specific", "unambiguous", "affirmative action", "other purposes"]
    },
    {
        "section": "Section 7",
        "title": "Data Principal Rights",
        "content": "Data Principals have the right to obtain information about their personal data processing, the right to correction, the right to erasure, and the right of grievance redressal.",
        "keywords": ["rights", "information", "correction", "erasure", "grievance redressal"]
    },
    {
        "section": "Section 8",
        "title": "Data Fiduciary Obligations",
        "content": "A Data Fiduciary shall implement reasonable security safeguards to prevent personal data breaches, ensure completeness and accuracy of data, and erase personal data when the purpose is served.",
        "keywords": ["obligations", "security safeguards", "breach", "retention", "accuracy", "erase"]
    },
    {
        "section": "Section 9",
        "title": "Processing of Children's Data",
        "content": "The Data Fiduciary shall obtain verifiable consent of the parent or lawful guardian before processing any personal data of a child. No tracking or behavioral monitoring of children is permitted.",
        "keywords": ["children", "minor", "parent", "guardian", "verifiable consent", "tracking", "monitoring"]
    },
    {
        "section": "Section 11",
        "title": "Significant Data Fiduciary",
        "content": "The Central Government may notify any Data Fiduciary or class of Data Fiduciaries as Significant Data Fiduciary based on data volume, sensitivity, and risk. They must appoint a Data Protection Officer and conduct Data Protection Impact Assessments.",
        "keywords": ["significant", "SDF", "data protection officer", "DPO", "impact assessment", "DPIA"]
    },
    {
        "section": "Section 12",
        "title": "Right to Erasure",
        "content": "A Data Principal shall have the right to demand the erasure of her personal data upon withdrawal of consent or when the purpose of processing is no longer served.",
        "keywords": ["erasure", "delete", "remove", "withdrawal"]
    },
    {
        "section": "Section 15",
        "title": "Consent Manager",
        "content": "A Consent Manager is an entity registered with the Data Protection Board that enables a Data Principal to give, manage, review, and withdraw her consent through an accessible, transparent, and interoperable platform.",
        "keywords": ["consent manager", "platform", "manage", "review", "withdraw"]
    },
    {
        "section": "Section 18",
        "title": "Penalties",
        "content": "Failure to take reasonable security safeguards to prevent personal data breach under Section 8(5) may result in penalties up to two hundred and fifty crore rupees. Breach in observance of duties regarding children may incur up to two hundred crore rupees.",
        "keywords": ["penalties", "fine", "breach", "rupees", "punishment"]
    },
    {
        "section": "Rule 6",
        "title": "Security Safeguards (2025)",
        "content": "Data Fiduciaries must implement appropriate technical and organizational measures, including encryption, data masking, access control, and periodic vulnerability assessments to protect personal data.",
        "keywords": ["security", "encryption", "masking", "access control", "technical measures", "safeguards"]
    },
    {
        "section": "Rule 7",
        "title": "Breach Notification",
        "content": "In the event of a personal data breach, the Data Fiduciary shall intimate the Board and each affected Data Principal in the prescribed form within 72 hours of becoming aware of the breach.",
        "keywords": ["breach notification", "72 hours", "inform", "board", "affected"]
    },
    {
        "section": "Definition",
        "title": "Data Principal",
        "content": "Data Principal means the individual to whom the personal data relates and where such individual is a child, includes the parents or lawful guardian of such a child.",
        "keywords": ["data principal", "individual", "relates", "child", "parent"]
    },
    {
        "section": "Definition",
        "title": "Data Fiduciary",
        "content": "Data Fiduciary means any person who alone or in conjunction with other persons determines the purpose and means of processing of personal data.",
        "keywords": ["data fiduciary", "determines", "purpose", "means", "controller"]
    },
    {
        "section": "Definition",
        "title": "Data Processor",
        "content": "Data Processor means any person who processes personal data on behalf of a Data Fiduciary.",
        "keywords": ["data processor", "on behalf", "processes"]
    }
]

def search_knowledge(query: str, top_k: int = 3) -> list[dict]:
    """
    Search the DPDP knowledge base using basic keyword overlap.
    """
    query_words = set(query.lower().replace(',', '').replace('.', '').split())
    scored_chunks = []
    
    for chunk in DPDP_KNOWLEDGE_CHUNKS:
        chunk_words = set(chunk["content"].lower().replace(',', '').replace('.', '').split())
        for kw in chunk["keywords"]:
            chunk_words.update(kw.lower().split())
        
        # Calculate overlap
        overlap = len(query_words.intersection(chunk_words))
        
        # Weight title/section
        if any(w in chunk["section"].lower() or w in chunk["title"].lower() for w in query_words):
            overlap += 2
            
        scored_chunks.append((overlap, chunk))
    
    # Sort by score descending
    scored_chunks.sort(key=lambda x: x[0], reverse=True)
    
    # Return top K with non-zero score (or just top K if we want to guarantee results)
    return [chunk for score, chunk in scored_chunks[:top_k] if score > 0] or [scored_chunks[0][1]]
