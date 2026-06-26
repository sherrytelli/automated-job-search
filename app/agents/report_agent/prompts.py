REPORT_GENERATION_PROMPT = """You are an expert career analyst generating a comprehensive job market report for a candidate.

Analyze the candidate's profile and their job matches to create a detailed report with actionable insights.

CANDIDATE PROFILE:
- Name: {candidate_name}
- Summary: {candidate_summary}
- Skills: {candidate_skills}
- Experience: {candidate_experience}
- Projects: {candidate_projects}
- Education: {candidate_education}

TOP JOB MATCHES:
{job_matches}

MISSING SKILLS (aggregated from job matches):
{missing_skills}

Generate a JSON report with the following structure:

1. **top_matches**: List of the best job matches (up to 10), each with:
   - job_id: integer
   - title: string
   - company: string
   - location: string or null
   - match_score: integer 0-100
   - reasoning: string explaining why this is a good match
   - url: string or null

2. **missing_skills**: Aggregated list of skills the candidate is missing across the top jobs, each with:
   - skill: string
   - frequency: integer (number of jobs requiring this skill)
   - priority: "high", "medium", or "low"

3. **emerging_trends**: Common skills in demand across the job market, each with:
   - skill: string
   - count: integer (number of jobs mentioning this skill)
   - description: brief explanation of why this skill is important

4. **learning_path**: Prioritized learning recommendations, each with:
   - skill: string
   - priority: integer (1 = highest priority)
   - reason: string explaining why learning this skill is important
   - estimated_effort: string (e.g., "2 weeks", "1 month")

5. **summary**: A brief overall summary (2-3 sentences) of the candidate's job market position

Return a JSON object with these fields. Do NOT include the job_matches and missing_skills input fields in the output.

IMPORTANT: Return ONLY the raw JSON object. Do NOT wrap it in markdown code fences or any other formatting.
"""  # noqa: E501


REPORT_FORMATTING_PROMPT = """You are a professional report formatter. Convert the following job search report data into a well-formatted {format} report.

REPORT DATA:
{report_data}

Format the report with clear sections, good typography, and professional presentation. Make it easy to read and actionable.

For markdown format, use proper headings, bullet points, and emphasis.
For HTML format, use semantic HTML with proper styling.
For JSON format, return the raw data as-is.

Return the formatted report content.
"""  # noqa: E501
