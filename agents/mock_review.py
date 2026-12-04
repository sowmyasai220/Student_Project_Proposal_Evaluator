def run_mock_review(proposal, evidence, technical_a2a):
    """Deterministic offline demo path; configure Groq/Ollama for actual LLM reasoning."""
    lower = proposal.lower()
    missing = [x for x in ['problem statement','objectives','methodology','budget','evaluation'] if x not in lower]
    cost_flag = 'above INR 5,000' if any(x in lower for x in ['6000','7000','8000','10000']) else 'requires itemised cost confirmation'
    return ("PROPOSAL ANALYST: Review the submitted proposal against the retrieved rubric. "
            f"Potentially missing labelled sections: {', '.join(missing) if missing else 'No obvious missing section labels'}. "
            "Check that objectives are measurable and scope fits one semester.\n\n"
            "TECHNICAL REVIEWER: " + str(technical_a2a) + "\n\n"
            "BUDGET REVIEWER: Budget assessment: " + cost_flag + ". The department policy sets a standard ceiling of INR 5,000; any amount above it needs written faculty approval. "
            "Verify each expense, quantity, and unit cost before approval.")
