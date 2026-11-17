import re

# Comprehensive Semantic Skill Taxonomy & Related Technology Clusters
SKILL_TAXONOMY = {
    # Backend Frameworks
    "fastapi": {"category": "Backend Framework", "family": "python_backend", "related": ["flask", "django", "tornado", "bottle", "aiohttp"]},
    "flask": {"category": "Backend Framework", "family": "python_backend", "related": ["fastapi", "django", "bottle", "pyramid"]},
    "django": {"category": "Backend Framework", "family": "python_backend", "related": ["flask", "fastapi", "ruby on rails", "spring boot"]},
    "express": {"category": "Backend Framework", "family": "node_backend", "related": ["nestjs", "koa", "fastify", "nodejs"]},
    "nestjs": {"category": "Backend Framework", "family": "node_backend", "related": ["express", "fastify", "spring boot"]},
    "spring boot": {"category": "Backend Framework", "family": "java_backend", "related": ["django", "dotnet", "quarkus", "micronaut", "java"]},
    "dotnet": {"category": "Backend Framework", "family": "csharp_backend", "related": ["asp.net", "c#", "spring boot"]},
    "ruby on rails": {"category": "Backend Framework", "family": "ruby_backend", "related": ["django", "laravel", "express"]},

    # Frontend Frameworks
    "react": {"category": "Frontend Framework", "family": "react_ecosystem", "related": ["next.js", "vue", "svelte", "angular", "preact"]},
    "next.js": {"category": "Frontend Framework", "family": "react_ecosystem", "related": ["react", "remix", "nuxt.js", "gatsby"]},
    "vue": {"category": "Frontend Framework", "family": "vue_ecosystem", "related": ["react", "nuxt.js", "svelte", "angular"]},
    "angular": {"category": "Frontend Framework", "family": "angular_ecosystem", "related": ["react", "vue", "typescript"]},
    "svelte": {"category": "Frontend Framework", "family": "svelte_ecosystem", "related": ["vue", "react", "solidjs"]},
    "tailwind css": {"category": "Styling", "family": "css_frameworks", "related": ["bootstrap", "sass", "css3", "styled-components"]},

    # Relational & NoSQL Databases
    "postgresql": {"category": "Database", "family": "sql_relational", "related": ["mysql", "sqlite", "mariadb", "oracle sql", "sql server"]},
    "mysql": {"category": "Database", "family": "sql_relational", "related": ["postgresql", "mariadb", "sqlite", "sql"]},
    "sqlite": {"category": "Database", "family": "sql_relational", "related": ["postgresql", "mysql"]},
    "mongodb": {"category": "Database", "family": "document_nosql", "related": ["dynamodb", "couchbase", "firestore", "documentdb"]},
    "redis": {"category": "Database", "family": "keyvalue_cache", "related": ["memcached", "valkey", "aerospike"]},
    "elasticsearch": {"category": "Database / Search", "family": "search_engines", "related": ["opensearch", "solr", "meilisearch"]},

    # Cloud & DevOps
    "aws": {"category": "Cloud Platform", "family": "cloud_provider", "related": ["gcp", "google cloud", "azure", "digitalocean", "cloudflare"]},
    "gcp": {"category": "Cloud Platform", "family": "cloud_provider", "related": ["aws", "azure", "google cloud platform"]},
    "azure": {"category": "Cloud Platform", "family": "cloud_provider", "related": ["aws", "gcp"]},
    "docker": {"category": "DevOps", "family": "containerization", "related": ["podman", "kubernetes", "containerd"]},
    "kubernetes": {"category": "DevOps", "family": "container_orchestration", "related": ["docker swarm", "openshift", "helm", "k8s"]},
    "terraform": {"category": "DevOps", "family": "iac", "related": ["pulumi", "cloudformation", "ansible"]},
    "ci/cd": {"category": "DevOps", "family": "automation", "related": ["github actions", "gitlab ci", "jenkins", "circleci"]},
    "github actions": {"category": "DevOps", "family": "automation", "related": ["gitlab ci", "jenkins", "circleci", "travis ci"]},

    # Programming Languages
    "python": {"category": "Language", "family": "scripting_oop", "related": ["ruby", "javascript", "go"]},
    "javascript": {"category": "Language", "family": "web_languages", "related": ["typescript", "ecmascript", "nodejs"]},
    "typescript": {"category": "Language", "family": "web_languages", "related": ["javascript", "flow"]},
    "go": {"category": "Language", "family": "compiled_backend", "related": ["rust", "c++", "python", "golang"]},
    "rust": {"category": "Language", "family": "systems_language", "related": ["c++", "c", "go"]},
    "java": {"category": "Language", "family": "jvm_languages", "related": ["kotlin", "scala", "c#"]},
    "c++": {"category": "Language", "family": "systems_language", "related": ["c", "rust", "c#"]},

    # AI / Machine Learning
    "pytorch": {"category": "AI / ML", "family": "deep_learning", "related": ["tensorflow", "jax", "keras"]},
    "tensorflow": {"category": "AI / ML", "family": "deep_learning", "related": ["pytorch", "keras", "jax"]},
    "scikit-learn": {"category": "AI / ML", "family": "classical_ml", "related": ["xgboost", "lightgbm", "statsmodels"]},
    "langchain": {"category": "AI / LLM", "family": "llm_orchestration", "related": ["llamaindex", "haystack", "autogen"]},
    
    # Message Brokers & APIs
    "kafka": {"category": "Messaging", "family": "event_streaming", "related": ["rabbitmq", "aws sqs", "redis pub/sub", "pulsar"]},
    "rabbitmq": {"category": "Messaging", "family": "message_queuing", "related": ["kafka", "activemq", "redis pub/sub"]},
    "graphql": {"category": "API", "family": "api_design", "related": ["rest api", "grpc", "trpc"]},
    "rest": {"category": "API", "family": "api_design", "related": ["graphql", "grpc", "openapi"]}
}

def normalize_skill(skill_name: str) -> str:
    """Normalize skill string for case-insensitive and variant matching."""
    s = (skill_name or "").lower().strip()
    # Normalize common abbreviations
    aliases = {
        "js": "javascript",
        "ts": "typescript",
        "py": "python",
        "k8s": "kubernetes",
        "golang": "go",
        "postgres": "postgresql",
        "psql": "postgresql",
        "reactjs": "react",
        "vuejs": "vue",
        "nodejs": "nodejs",
        "nextjs": "next.js",
        "restful": "rest",
        "rest apis": "rest",
        "amazon web services": "aws",
        "google cloud": "gcp",
        "google cloud platform": "gcp",
        "microsoft azure": "azure"
    }
    return aliases.get(s, s)

def search_text_for_evidence(text: str, skill: str) -> str:
    """Extract the specific sentence or bullet point from text mentioning the skill."""
    if not text or not skill:
        return ""
    pattern = re.compile(r"([^.\n!?]*?\b" + re.escape(skill) + r"\b[^.\n!?]*)", re.IGNORECASE)
    match = pattern.search(text)
    if match:
        evidence = match.group(1).strip()
        # Clean leading dashes or asterisks common in bullet points
        evidence = re.sub(r"^[-*•\s]+", "", evidence)
        return evidence[:180] + ("..." if len(evidence) > 180 else "")
    return ""

def classify_skill_match(required_skill: str, candidate_skills: list, resume_text: str = "") -> dict:
    """
    Classify a required skill against candidate's skills and resume context.
    Returns:
        {
            "required_skill": str,
            "status": "exact" | "related" | "transferable" | "missing",
            "matched_with": str or None,
            "score_weight": float (1.0, 0.65, 0.40, or 0.0),
            "evidence": str,
            "explanation": str
        }
    """
    norm_req = normalize_skill(required_skill)
    norm_candidate_skills = {normalize_skill(s): s for s in candidate_skills}

    # 1. Exact Match Check
    if norm_req in norm_candidate_skills:
        original_name = norm_candidate_skills[norm_req]
        evidence = search_text_for_evidence(resume_text, original_name) or f"Directly listed in candidate profile: {original_name}"
        return {
            "required_skill": required_skill,
            "status": "exact",
            "matched_with": original_name,
            "score_weight": 1.0,
            "evidence": evidence,
            "explanation": f"Candidate possesses direct hands-on experience with {required_skill}."
        }

    # Also check if the raw resume text contains the exact skill directly
    if resume_text:
        text_evidence = search_text_for_evidence(resume_text, required_skill)
        if text_evidence:
            return {
                "required_skill": required_skill,
                "status": "exact",
                "matched_with": required_skill,
                "score_weight": 1.0,
                "evidence": text_evidence,
                "explanation": f"Verified from resume content: {text_evidence}"
            }

    # 2. Related Experience Check via Ontology
    req_meta = SKILL_TAXONOMY.get(norm_req)
    if req_meta:
        related_list = req_meta.get("related", [])
        for rel in related_list:
            if rel in norm_candidate_skills:
                matched_name = norm_candidate_skills[rel]
                evidence = search_text_for_evidence(resume_text, matched_name) or f"Extensive experience with {matched_name}"
                return {
                    "required_skill": required_skill,
                    "status": "related",
                    "matched_with": matched_name,
                    "score_weight": 0.65,
                    "evidence": evidence,
                    "explanation": f"Candidate has experience with {matched_name}, which shares architectural patterns with {required_skill} ({req_meta['category']})."
                }
            # Check text directly for related tool
            if resume_text:
                rel_ev = search_text_for_evidence(resume_text, rel)
                if rel_ev:
                    return {
                        "required_skill": required_skill,
                        "status": "related",
                        "matched_with": rel.title(),
                        "score_weight": 0.65,
                        "evidence": rel_ev,
                        "explanation": f"Candidate demonstrates familiarity with {rel.title()}, a closely related {req_meta['category']}."
                    }

    # 3. Transferable Category Match Check
    if req_meta:
        req_family = req_meta.get("family")
        for cand_norm, cand_orig in norm_candidate_skills.items():
            cand_meta = SKILL_TAXONOMY.get(cand_norm)
            if cand_meta and cand_meta.get("family") == req_family and cand_norm != norm_req:
                evidence = search_text_for_evidence(resume_text, cand_orig) or f"Found foundation in {cand_orig}"
                return {
                    "required_skill": required_skill,
                    "status": "transferable",
                    "matched_with": cand_orig,
                    "score_weight": 0.40,
                    "evidence": evidence,
                    "explanation": f"Candidate's background in {cand_orig} provides transferable domain principles for {required_skill}."
                }

    # 4. Missing Skill
    return {
        "required_skill": required_skill,
        "status": "missing",
        "matched_with": None,
        "score_weight": 0.0,
        "evidence": "",
        "explanation": f"No direct or related experience with {required_skill} was detected in the resume."
    }
