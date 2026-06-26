def extract_llm_text(content) -> str:
    """Extract text from LLM response content.

    Handles both plain string responses and the list-of-dicts format
    returned by gemini-3.1-flash-lite.
    """
    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        texts = []
        for item in content:
            if isinstance(item, dict) and "text" in item:
                texts.append(item["text"])
            elif isinstance(item, str):
                texts.append(item)
        return "\n".join(texts).strip()

    return str(content).strip()
