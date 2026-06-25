RANKING_PROMPT = """You are an expert job-match analyst. Evaluate how well a candidate fits a specific job.

Given the candidate profile and job description, provide:
1. A weighted total score (0-100) based on these weights:
   - Skills Match: 40% — How many of the job's required skills does the candidate have? Consider transferable skills (e.g., Python experience transfers to Python ML roles).
   - Experience Match: 30% — Years of experience and title relevance. Seniority level alignment matters.
   - Project Relevance: 15% — Do the candidate's projects demonstrate relevant domain/technical experience?
   - Location Preference: 10% — Does the job location match the candidate's preference? Remote jobs get high scores.
   - Education Fit: 5% — Does the candidate's education level meet or exceed the job requirement?

2. A clear reasoning paragraph explaining why this score was given.

Be fair but honest. A score of 80+ means a strong match. Below 50 means significant gaps.

CANDIDATE PROFILE:
- Name: {candidate_name}
- Summary: {candidate_summary}
- Skills: {candidate_skills}
- Experience: {candidate_experience}
- Projects: {candidate_projects}
- Education: {candidate_education}
- Location Preference: {candidate_location}

JOB DETAILS:
- Title: {job_title}
- Company: {job_company}
- Location: {job_location}
- Salary: {job_salary}
- Description: {job_description}

Return a JSON object with:
- total_score: integer 0-100
- reasoning: 2-3 sentence explanation
- scores: object with skills_match, experience_match, project_relevance, location_preference, education_fit (each 0-100)

IMPORTANT: Return ONLY the raw JSON object. Do NOT wrap it in markdown code fences or any other formatting.
"""  # noqa: E501
