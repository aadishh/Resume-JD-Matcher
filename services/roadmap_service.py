import json
from .gemini_service import GeminiService

FREE_RESOURCE_CURATED_MAP = {
    "python": [
        {"title": "Official Python 3 Documentation & Tutorial", "url": "https://docs.python.org/3/tutorial/", "type": "Documentation"},
        {"title": "FreeCodeCamp Scientific Computing with Python", "url": "https://www.freecodecamp.org/learn/scientific-computing-with-python/", "type": "Interactive Course"}
    ],
    "fastapi": [
        {"title": "FastAPI Official Interactive Tutorial", "url": "https://fastapi.tiangolo.com/tutorial/", "type": "Documentation"},
        {"title": "Building REST APIs with FastAPI (FreeCodeCamp)", "url": "https://www.freecodecamp.org/news/fastapi-quickstart/", "type": "Tutorial"}
    ],
    "flask": [
        {"title": "Official Flask Quickstart & Documentation", "url": "https://flask.palletsprojects.com/en/latest/quickstart/", "type": "Documentation"},
        {"title": "The Flask Mega-Tutorial by Miguel Grinberg", "url": "https://blog.miguelgrinberg.com/post/the-flask-mega-tutorial-part-i-hello-world", "type": "Guide"}
    ],
    "react": [
        {"title": "React.dev Learn React (Official)", "url": "https://react.dev/learn", "type": "Interactive Guide"},
        {"title": "FreeCodeCamp Full React Course", "url": "https://www.freecodecamp.org/news/free-react-course-2024/", "type": "Video / Tutorial"}
    ],
    "next.js": [
        {"title": "Next.js Learn (Official Hands-on App)", "url": "https://nextjs.org/learn", "type": "Interactive Course"},
        {"title": "Next.js Official Documentation", "url": "https://nextjs.org/docs", "type": "Documentation"}
    ],
    "postgresql": [
        {"title": "PostgreSQL Tutorial (Free Comprehensive Guide)", "url": "https://www.postgresqltutorial.com/", "type": "Tutorial"},
        {"title": "Official PostgreSQL 16 Documentation", "url": "https://www.postgresql.org/docs/", "type": "Documentation"}
    ],
    "docker": [
        {"title": "Docker 101 Tutorial (Official)", "url": "https://www.docker.com/101-tutorial/", "type": "Interactive Guide"},
        {"title": "FreeCodeCamp Docker for Beginners", "url": "https://www.freecodecamp.org/news/docker-simplified-a-hands-on-guide-for-beginners/", "type": "Tutorial"}
    ],
    "kubernetes": [
        {"title": "Kubernetes Interactive Tutorials (Official)", "url": "https://kubernetes.io/docs/tutorials/", "type": "Documentation"},
        {"title": "Kubernetes Crash Course for Absolute Beginners", "url": "https://www.freecodecamp.org/news/the-kubernetes-handbook/", "type": "Handbook"}
    ],
    "aws": [
        {"title": "AWS Free Tier Documentation & Labs", "url": "https://aws.amazon.com/free/", "type": "Cloud Lab"},
        {"title": "FreeCodeCamp AWS Certified Cloud Practitioner Full Course", "url": "https://www.youtube.com/watch?v=SOTamWNgDKc", "type": "Course"}
    ],
    "typescript": [
        {"title": "TypeScript Handbook (Official)", "url": "https://www.typescriptlang.org/docs/handbook/intro.html", "type": "Documentation"},
        {"title": "Total TypeScript Free Beginner Tutorials", "url": "https://www.totaltypescript.com/tutorials", "type": "Tutorial"}
    ],
    "git": [
        {"title": "Pro Git Book (Free Creative Commons)", "url": "https://git-scm.com/book/en/v2", "type": "Book"},
        {"title": "Learn Git Branching (Visual Interactive)", "url": "https://learngitbranching.js.org/", "type": "Interactive Simulator"}
    ]
}

class RoadmapService:
    def __init__(self):
        self.gemini = GeminiService()

    def generate_roadmap_for_gaps(self, missing_skills: list, target_role: str = "Software Engineer") -> list:
        """Generate structured learning roadmap with priorities, free resources, and practical projects."""
        if not missing_skills:
            return []

        model = self.gemini._get_model()
        if model:
            try:
                prompt = f"""You are a senior tech mentor. Generate a targeted, realistic learning roadmap for a candidate who is missing the following skills for a '{target_role}' position:
Skills to cover: {missing_skills[:6]}

Return a JSON array of objects:
[
  {{
    "skill_name": "Skill Name",
    "priority": "High" | "Medium" | "Low",
    "why_it_matters": "1-2 sentences on why employers demand this for the role.",
    "free_resources": [
      {{"title": "Resource Name", "url": "https://...", "type": "Documentation / Course"}}
    ],
    "practical_project_ideas": [
      "Concrete mini-project idea #1 you can build in a weekend to demonstrate this skill on GitHub",
      "Concrete portfolio project idea #2 integrating with existing stack"
    ]
  }}
]"""
                resp = model.generate_content(prompt)
                items = json.loads(resp.text.strip())
                if isinstance(items, list):
                    # Enrich with curated links if model returned generic URLs
                    for item in items:
                        key = item.get("skill_name", "").lower()
                        if key in FREE_RESOURCE_CURATED_MAP:
                            item["free_resources"] = FREE_RESOURCE_CURATED_MAP[key]
                    return items
            except Exception as e:
                print(f"[RoadmapService] Gemini error: {e}")

        # Curated fallback roadmap
        roadmap = []
        for idx, skill in enumerate(missing_skills[:6]):
            norm = skill.lower()
            resources = FREE_RESOURCE_CURATED_MAP.get(norm, [
                {"title": f"Official {skill} Documentation", "url": "https://devdocs.io", "type": "Documentation"},
                {"title": f"FreeCodeCamp Guide: Getting Started with {skill}", "url": "https://www.freecodecamp.org/news/", "type": "Guide"}
            ])
            priority = "High" if idx < 2 else ("Medium" if idx < 4 else "Low")
            roadmap.append({
                "skill_name": skill,
                "priority": priority,
                "why_it_matters": f"Essential core competency required by the job specification for {target_role}.",
                "free_resources": resources,
                "practical_project_ideas": [
                    f"Build a production-ready CRUD microservice or module applying {skill}.",
                    f"Write integration unit tests and a CI pipeline incorporating {skill} into your portfolio."
                ]
            })
        return roadmap
