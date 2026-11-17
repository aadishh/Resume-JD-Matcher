import re
from .gemini_service import GeminiService

class ResumeOptimizerService:
    def __init__(self):
        self.gemini = GeminiService()

    def optimize_bullet_point(self, original_bullet: str, target_role: str = "", context: str = "") -> dict:
        """
        Rewrite a weak resume bullet point into a punchy, impact-driven statement.
        Never fabricates metrics; instead uses placeholder bracket [e.g. by X%] if user hasn't provided one.
        """
        bullet_clean = original_bullet.strip()
        if not bullet_clean:
            return {"error": "Empty bullet point provided"}

        model = self.gemini._get_model()
        if model:
            try:
                prompt = f"""You are a professional resume editor. Rewrite this resume bullet point into an impactful accomplishment statement.
STRICT CONSTRAINT: Never fabricate companies, technologies, or specific unearned achievements. If adding impact structure, guide the candidate to fill in their real metric using brackets like [e.g., by 30%].

Target Role Context: {target_role or 'Software Professional'}
Original Bullet Point: "{bullet_clean}"

Return a JSON object with:
{{
  "original": "{bullet_clean}",
  "improved_bullets": [
    "Option 1: Action-oriented rewrite emphasizing ownership and technical execution",
    "Option 2: Impact-oriented rewrite emphasizing business outcome and performance",
    "Option 3: Concise, punchy ATS-optimized version"
  ],
  "action_verb_used": "e.g., Spearheaded, Orchestrated, Engineered",
  "critique": "Explanation of why the original was weak and what was improved."
}}"""
                resp = model.generate_content(prompt)
                import json
                return json.loads(resp.text.strip())
            except Exception as e:
                print(f"[Optimizer] Gemini error: {e}")

        # Rule-based fallback optimizer
        return self._heuristic_bullet_rewrite(bullet_clean)

    def optimize_summary(self, current_summary: str, target_role: str, top_skills: list) -> dict:
        """Rewrite professional summary to align with a target role."""
        model = self.gemini._get_model()
        if model:
            try:
                prompt = f"""You are an executive resume writer. Enhance this professional summary for a candidate targeting '{target_role}'.
Top verified skills: {top_skills[:6]}
Original Summary: "{current_summary}"
STRICT CONSTRAINT: Do not invent false experience or degrees.

Return a JSON object:
{{
  "optimized_summary": "Compelling 3-4 sentence professional summary highlighting candidate's core strengths.",
  "key_hooks": ["2-3 key technical highlights"]
}}"""
                resp = model.generate_content(prompt)
                import json
                return json.loads(resp.text.strip())
            except Exception as e:
                print(f"[Optimizer] Summary error: {e}")

        skills_str = ", ".join(top_skills[:4]) if top_skills else "modern software engineering"
        return {
            "optimized_summary": (
                f"Results-driven professional with hands-on expertise in {skills_str}. "
                f"Demonstrated success delivering reliable, scalable solutions with clean code principles. "
                f"Eager to contribute technical proficiency and problem-solving skills to high-impact {target_role or 'engineering'} opportunities."
            ),
            "key_hooks": ["Core technology stack proficiency", "Production-grade development"]
        }

    def _heuristic_bullet_rewrite(self, text: str) -> dict:
        # Detect leading weak verbs
        weak_verbs = {
            "worked on": "Engineered",
            "responsible for": "Spearheaded",
            "helped with": "Collaborated on",
            "did": "Executed",
            "made": "Architected",
            "managed": "Orchestrated",
            "handled": "Administered"
        }
        rewritten = text
        for weak, strong in weak_verbs.items():
            if rewritten.lower().startswith(weak):
                rewritten = strong + rewritten[len(weak):]
                break

        return {
            "original": text,
            "improved_bullets": [
                f"{rewritten.rstrip('.')} to increase efficiency and streamline system workflows.",
                f"Successfully implemented {text.lstrip()} [achieving measurable performance improvement of X%].",
                f"Engineered and deployed {text.lstrip()} adhering to production best practices."
            ],
            "action_verb_used": "Engineered",
            "critique": "Replaced passive phrasing with an active verb and added an accomplishment framework."
        }
