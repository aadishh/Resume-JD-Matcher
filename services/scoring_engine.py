from config import Config

def calculate_deterministic_score(skill_classifications: list,
                                  exp_alignment: dict,
                                  edu_alignment: dict,
                                  domain_alignment: dict) -> dict:
    """
    Calculate deterministic match score based on structured facts and transparent weights.
    Guarantees consistent, explainable results bounded strictly between 0 and 100.
    """
    weights = Config.SCORING_WEIGHTS

    # 1. Skills Component (0 - 100 raw)
    if not skill_classifications:
        skills_raw_score = 50.0  # Neutral baseline if no specific skills listed
    else:
        total_weight_sum = sum(item.get("score_weight", 0.0) for item in skill_classifications)
        skills_raw_score = (total_weight_sum / len(skill_classifications)) * 100.0

    # 2. Experience Component (0 - 100 raw)
    # exp_alignment: {"years_required": int, "years_found": int, "seniority_matched": bool}
    years_req = max(1, exp_alignment.get("years_required", 2))
    years_found = max(0, exp_alignment.get("years_found", 0))
    
    if years_found >= years_req:
        exp_raw_score = 100.0
    elif years_found > 0:
        ratio = years_found / years_req
        exp_raw_score = min(90.0, max(25.0, ratio * 100.0))
    else:
        exp_raw_score = 30.0 if not exp_alignment.get("strict_years", False) else 10.0

    if exp_alignment.get("seniority_matched", True) is False:
        exp_raw_score = max(15.0, exp_raw_score * 0.75)

    # 3. Education Component (0 - 100 raw)
    # edu_alignment: {"matched": bool, "level_required": str, "level_found": str}
    if edu_alignment.get("matched", True):
        edu_raw_score = 100.0
    elif edu_alignment.get("level_found"):
        edu_raw_score = 65.0  # Possesses education, but different major or slightly lower level
    else:
        edu_raw_score = 40.0

    # 4. Domain & Projects Component (0 - 100 raw)
    # domain_alignment: {"relevant_projects_count": int, "domain_match": bool}
    proj_count = domain_alignment.get("relevant_projects_count", 0)
    has_domain = domain_alignment.get("domain_match", False)

    domain_raw_score = 0.0
    if has_domain:
        domain_raw_score += 50.0
    if proj_count >= 2:
        domain_raw_score += 50.0
    elif proj_count == 1:
        domain_raw_score += 35.0
    else:
        domain_raw_score += 15.0

    # Compute final weighted score
    w_skills = weights["skills"]
    w_exp = weights["experience"]
    w_edu = weights["education"]
    w_domain = weights["domain"]

    final_score = (
        (skills_raw_score * w_skills) +
        (exp_raw_score * w_exp) +
        (edu_raw_score * w_edu) +
        (domain_raw_score * w_domain)
    )

    final_rounded = max(0, min(100, int(round(final_score))))

    return {
        "overall_score": final_rounded,
        "breakdown": {
            "skills_score": int(round(skills_raw_score)),
            "experience_score": int(round(exp_raw_score)),
            "education_score": int(round(edu_raw_score)),
            "domain_score": int(round(domain_raw_score))
        },
        "weights": {
            "skills": int(w_skills * 100),
            "experience": int(w_exp * 100),
            "education": int(w_edu * 100),
            "domain": int(w_domain * 100)
        },
        "formula_explanation": (
            f"Score calculated deterministically: "
            f"{int(w_skills*100)}% Skills ({int(round(skills_raw_score))} pts) + "
            f"{int(w_exp*100)}% Experience ({int(round(exp_raw_score))} pts) + "
            f"{int(w_edu*100)}% Education ({int(round(edu_raw_score))} pts) + "
            f"{int(w_domain*100)}% Domain/Projects ({int(round(domain_raw_score))} pts)."
        )
    }
