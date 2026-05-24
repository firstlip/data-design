import json
import os
import re
import anthropic
import requests
from bs4 import BeautifulSoup

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))
MODEL = "claude-sonnet-4-6"

EXPERT_SYSTEM_PROMPT = """You are an expert resume writer with 15 years of experience helping professionals land jobs at top companies. You write concise, achievement-focused resumes that pass ATS screening and impress human reviewers.

Rules you always follow:
- Lead every bullet with a strong action verb
- Quantify achievements wherever possible (%, $, time saved, team size)
- Mirror the exact language and keywords from the job description
- Never fabricate experience — only reframe and emphasize what exists
- Keep the resume to one page unless the candidate has 10+ years of experience
- Output only valid HTML using the structure provided — no markdown, no explanation"""

ANALYZE_PROMPT = """Extract structured metadata from this job description. Return ONLY a JSON object with these exact keys:

{
  "title": "exact job title",
  "company": "company name or empty string if unknown",
  "seniority": "junior | mid | senior | lead | staff | principal",
  "skills": ["skill1", "skill2", ...],
  "key_requirements": ["requirement1", "requirement2", ...]
}

Job description:
"""

BUILD_PROMPT_TEMPLATE = """Tailor the resume below to the job description. Reorder sections, rewrite bullets, and adjust the summary to emphasize the most relevant experience and skills. Keep all dates and employers accurate — never invent experience.

Return ONLY the complete HTML for the resume body using the same HTML structure as the base resume. Do not include <html>, <head>, or <body> tags — only the inner resume content.

---
JOB DESCRIPTION:
{jd_text}

---
KEY REQUIREMENTS:
{requirements}

---
BASE RESUME HTML:
{base_html}
"""

BLANK_RESUME_SCAFFOLD = """<div class="resume">
  <header class="resume-header">
    <h1 class="name">[Your Full Name]</h1>
    <div class="contact">[City, State] · [email@example.com] · [LinkedIn URL] · [Phone]</div>
  </header>
  <section class="resume-section">
    <h2>Summary</h2>
    <p>[Professional summary — tailor this to the role]</p>
  </section>
  <section class="resume-section">
    <h2>Experience</h2>
    <div class="job">
      <div class="job-header">
        <span class="job-title">[Job Title]</span>
        <span class="job-company">[Company Name]</span>
        <span class="job-dates">[Start] – [End]</span>
      </div>
      <ul>
        <li>[Achievement bullet 1]</li>
        <li>[Achievement bullet 2]</li>
      </ul>
    </div>
  </section>
  <section class="resume-section">
    <h2>Skills</h2>
    <p>[Comma-separated list of relevant skills]</p>
  </section>
  <section class="resume-section">
    <h2>Education</h2>
    <div class="job">
      <div class="job-header">
        <span class="job-title">[Degree]</span>
        <span class="job-company">[Institution]</span>
        <span class="job-dates">[Year]</span>
      </div>
    </div>
  </section>
</div>"""


def fetch_jd_from_url(url: str) -> str:
    """Fetch and extract job description text from a URL."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; ResumeBuilder/1.0)"}
    resp = requests.get(url, headers=headers, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    for tag in soup(["script", "style", "nav", "header", "footer", "aside"]):
        tag.decompose()

    # Try common job description containers first
    for selector in [
        "[data-automation='jobAdDetails']",
        ".job-description",
        ".jobDescriptionContent",
        "#job-details",
        ".description__text",
        "article",
        "main",
    ]:
        el = soup.select_one(selector)
        if el:
            return el.get_text(separator="\n", strip=True)[:8000]

    return soup.get_text(separator="\n", strip=True)[:8000]


def analyze_jd(jd_text: str) -> dict:
    """Extract structured metadata from a job description."""
    resp = client.messages.create(
        model=MODEL,
        max_tokens=512,
        system=[
            {
                "type": "text",
                "text": EXPERT_SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": ANALYZE_PROMPT + jd_text[:4000]}],
    )
    raw = resp.content[0].text.strip()
    # Strip markdown code fences if present
    raw = re.sub(r"^```[a-z]*\n?", "", raw)
    raw = re.sub(r"\n?```$", "", raw)
    return json.loads(raw)


def build_resume(jd_text: str, jd_metadata: dict, base_html: str | None = None) -> str:
    """Generate a tailored HTML resume body."""
    if base_html is None:
        base_html = BLANK_RESUME_SCAFFOLD

    requirements_text = "\n".join(f"- {r}" for r in jd_metadata.get("key_requirements", []))

    prompt = BUILD_PROMPT_TEMPLATE.format(
        jd_text=jd_text[:4000],
        requirements=requirements_text,
        base_html=base_html,
    )

    resp = client.messages.create(
        model=MODEL,
        max_tokens=4096,
        system=[
            {
                "type": "text",
                "text": EXPERT_SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text.strip()
