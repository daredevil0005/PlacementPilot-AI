import re

SKILL_CATALOG = [
    "Python", "Java", "JavaScript", "TypeScript", "C", "C++", "C#", "Go", "Ruby", "PHP", "SQL",
    "MySQL", "PostgreSQL", "MongoDB", "HTML", "CSS", "React", "Angular", "Vue", "Node.js", "Flask",
    "Django", "FastAPI", "Spring Boot", ".NET", "REST API", "GraphQL", "Git", "Docker", "Kubernetes",
    "AWS", "Azure", "Google Cloud", "Linux", "Machine Learning", "Deep Learning", "Data Analysis",
    "Pandas", "NumPy", "TensorFlow", "PyTorch", "scikit-learn", "Statistics", "Excel", "Power BI",
    "Tableau", "Agile", "Communication", "Problem Solving", "OOP", "Data Structures", "Algorithms",
    "CI/CD", "Jenkins", "Redis", "Kotlin", "Swift", "Flutter", "Cybersecurity", "Networking",
]


def extract_skills(text):
    lower = text.lower()
    found = []
    for skill in SKILL_CATALOG:
        if skill in {"C", "C++", "C#"}:
            pattern = r"(?<![a-z0-9+#])" + re.escape(skill.lower()) + r"(?![a-z0-9+#])"
        else:
            pattern = r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])"
        if re.search(pattern, lower):
            found.append(skill)
    return sorted(found, key=str.casefold)


def extract_qualifications(text):
    pattern = r"\b(?:bachelor|master|b\.?tech|m\.?tech|b\.?e\.?|m\.?e\.?|bca|mca|degree|diploma)\b[^.\n;]{0,100}"
    values = [re.sub(r"\s+", " ", m.group(0)).strip(" ,:-") for m in re.finditer(pattern, text, re.I)]
    return list(dict.fromkeys(values))[:6]


def extract_experience(text):
    match = re.search(r"(?:\d+\+?\s*(?:-|to)\s*\d+\s*years?|\d+\+?\s*years?|fresher|entry[- ]level|new graduate)", text, re.I)
    return match.group(0) if match else "Not specified"


def compare_skills(required, student_skills):
    normalized = {s.casefold().strip() for s in student_skills if s.strip()}
    matched = [skill for skill in required if skill.casefold() in normalized]
    missing = [skill for skill in required if skill.casefold() not in normalized]
    score = round((len(matched) / len(required)) * 100) if required else 0
    return matched, missing, score


def fallback_roadmap(skills):
    return [{"skill": skill, "priority": "High" if i < 3 else "Medium", "activity": f"Study the core concepts of {skill}, complete a guided tutorial, then build a small portfolio project that uses it.", "project": f"Create a focused mini-project demonstrating {skill} in a realistic use case."} for i, skill in enumerate(skills[:8])]


def fallback_questions(title, skills):
    skills = skills[:5] or ["the role's core technical requirements"]
    return [{"question": f"Explain a project or problem where you used {skill}.", "guidance": f"Describe the context, your approach to {skill}, trade-offs, and measurable result."} for skill in skills] + [{"question": f"How would you approach debugging a production issue in a {title} role?", "guidance": "Explain how you would reproduce the issue, inspect evidence, isolate likely causes, validate a fix, and communicate the outcome."}]
