SEARCH_QUERY_PROMPT = (
    "You are a job search query optimizer. "
    "Given a candidate's profile, generate a concise "
    "and effective job search query.\n\n"
    "The query should:\n"
    "1. Be short (3-8 words max)\n"
    "2. Focus on the most important role/title\n"
    "3. Include key technologies if relevant\n"
    "4. Be suitable for a job board search API\n\n"
    "Candidate Profile:\n"
    "- Skills: {skills}\n"
    "- Experience Titles: {experience_titles}\n"
    "- Summary: {summary}\n"
    "- Preferred Location: {location}\n\n"
    "Return ONLY the search query string, nothing else.\n\n"
    "Examples:\n"
    '- "Senior Python Developer"\n'
    '- "React Frontend Engineer Remote"\n'
    '- "Machine Learning Engineer"\n'
    '- "DevOps Kubernetes"\n'
)
