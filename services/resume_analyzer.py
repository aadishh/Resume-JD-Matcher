import re

def analyze_resume_quality(raw_text: str, file_type: str = "pdf") -> dict:
    """
    Perform a comprehensive ATS audit and resume quality analysis.
    Evaluates:
      - Essential contact information (Email, Phone, Links)
      - Standard ATS Section Headers (Summary, Experience, Education, Skills, Projects)
      - Quantifiable Achievements (Metrics, Numbers, %, $)
      - Action Verbs density
      - Word count & formatting health
    """
    text_lower = raw_text.lower()
    total_words = len(raw_text.split())

    # 1. Contact Info Assessment
    has_email = bool(re.search(r"[\w\.-]+@[\w\.-]+\.\w+", raw_text))
    has_phone = bool(re.search(r"(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", raw_text))
    has_links = bool(re.search(r"(linkedin\.com/in/|github\.com/|https?://)", text_lower))

    contact_score = 0
    if has_email: contact_score += 40
    if has_phone: contact_score += 30
    if has_links: contact_score += 30

    # 2. Section Headers Assessment
    sections_checked = {
        "Summary / Objective": bool(re.search(r"\b(summary|profile|about me|objective)\b", text_lower)),
        "Work Experience": bool(re.search(r"\b(experience|work history|employment|career)\b", text_lower)),
        "Education": bool(re.search(r"\b(education|academic|university|degree)\b", text_lower)),
        "Skills": bool(re.search(r"\b(skills|technical proficiencies|competencies)\b", text_lower)),
        "Projects": bool(re.search(r"\b(projects|portfolio|personal projects)\b", text_lower))
    }
    present_sections = [k for k, v in sections_checked.items() if v]
    missing_sections = [k for k, v in sections_checked.items() if not v]
    sections_score = int((len(present_sections) / len(sections_checked)) * 100)

    # 3. Quantifiable Impact & Metrics Assessment
    metric_matches = re.findall(r"\b(\d+[\.,]?\d*|\$\d+|\d+%\b|\d+x\b)", raw_text)
    metrics_count = len(metric_matches)
    metrics_score = min(100, int((metrics_count / 8) * 100))

    # 4. Action Verbs Density Assessment
    strong_action_verbs = [
        "architected", "developed", "spearheaded", "engineered", "implemented", "deployed",
        "optimized", "scaled", "orchestrated", "reduced", "increased", "designed",
        "streamlined", "automated", "mentored", "collaborated", "managed", "built"
    ]
    found_verbs = [v for v in strong_action_verbs if re.search(r"\b" + re.escape(v) + r"\b", text_lower)]
    verbs_score = min(100, int((len(found_verbs) / 6) * 100))

    # 5. Length & Formatting Assessment
    length_status = "Optimal"
    length_score = 100
    if total_words < 150:
        length_status = "Too short (under 150 words)"
        length_score = 40
    elif total_words > 1200:
        length_status = "Too long (over 1200 words)"
        length_score = 70

    # Calculate Overall ATS Compatibility Score
    ats_score = int(
        (contact_score * 0.20) +
        (sections_score * 0.35) +
        (metrics_score * 0.25) +
        (verbs_score * 0.10) +
        (length_score * 0.10)
    )

    # Generate Actionable Improvements
    improvements = []
    if not has_links:
        improvements.append("Add your LinkedIn profile or GitHub portfolio link for technical credibility.")
    if not has_phone:
        improvements.append("Include a direct phone number in your contact header.")
    if missing_sections:
        improvements.append(f"Add missing standard sections: {', '.join(missing_sections)}.")
    if metrics_count < 5:
        improvements.append("Quantify your achievements (e.g., 'Improved API throughput by 42%', 'Managed 5 microservices').")
    if len(found_verbs) < 4:
        improvements.append("Start bullet points with strong past-tense action verbs (e.g., Spearheaded, Engineered, Deployed).")

    return {
        "quality_score": ats_score,
        "ats_score": ats_score,
        "metrics_found_count": metrics_count,
        "action_verbs_found": found_verbs,
        "word_count": total_words,
        "length_status": length_status,
        "sections": {
            "present": present_sections,
            "missing": missing_sections,
            "score": sections_score
        },
        "contact_info": {
            "has_email": has_email,
            "has_phone": has_phone,
            "has_links": has_links,
            "score": contact_score
        },
        "weaknesses": improvements or ["Your resume follows strong ATS formatting conventions."]
    }
