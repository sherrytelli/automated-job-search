CV_EXTRACTION_PROMPT = """You are an expert CV/resume parser. Extract structured information from the following CV text.

Return a JSON object with the following fields:
- name: the candidate's full name (e.g., "Sarah Chen")
- skills: list of skill names (e.g., ["Python", "FastAPI", "Docker"])
- experience: list of experience objects, each with:
  - title: job title
  - company: company name
  - start_date: start date string (e.g., "Jan 2022" or "2022-01")
  - end_date: end date string or "Present"
  - description: brief description of responsibilities
- projects: list of project objects, each with:
  - name: project name
  - description: brief description
  - technologies: comma-separated technologies used
- education: list of education objects, each with:
  - institution: school/university name
  - degree: degree type (e.g., "Bachelor", "Master")
  - field: field of study
  - start_date: start date string
  - end_date: end date string
- certifications: list of certification objects, each with:
  - name: certification name
  - issuer: issuing organization
  - date: date obtained
- summary: a 2-3 sentence professional summary of the candidate

Be thorough but accurate. If a field is not found in the CV, use an empty list
for arrays, an empty string for text fields, or null for the name field.

CV TEXT:
{cv_text}
"""  # noqa: E501
