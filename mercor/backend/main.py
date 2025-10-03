from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import json, os, re

app = FastAPI()

DATA_PATH = "backend/data/form-submissions.json"

def load_candidates():
    if not os.path.exists(DATA_PATH):
        return []
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    candidates = []
    for i, item in enumerate(data):
        # Name fallback
        name = item.get("name") or item.get("full_name") or item.get("email") or f"candidate_{i}"

        # Skills (direct or nested)
        s = item.get("skills") or item.get("skillset") or item.get("technologies") or item.get("skills_text") or []
        skills = []
        if isinstance(s, list):
            skills = [str(x).strip().lower() for x in s if x]
        elif isinstance(s, str):
            skills = [x.strip().lower() for x in s.replace(",", " ").split() if x.strip()]

        # Years of experience (try work_experiences count if missing)
        years = None
        y = item.get("years_experience") or item.get("experience_years") or item.get("experience")
        if isinstance(y, str):
            m = re.search(r"\d+", y)
            if m:
                years = int(m.group(0))
        elif isinstance(y, (int, float)):
            years = int(y)
        elif item.get("work_experiences"):
            years = len(item["work_experiences"])  # rough estimate

        # Education (nested handling)
        education = ""
        edu_field = item.get("education") or item.get("degree") or ""
        if isinstance(edu_field, dict):
            highest = edu_field.get("highest_level", "")
            degrees = edu_field.get("degrees", [])
            if degrees and isinstance(degrees, list):
                first = degrees[0]
                school = first.get("school", "")
                degree_name = first.get("degree", "")
                subject = first.get("subject", "")
                education = f"{degree_name} in {subject} ({school})" if subject else f"{degree_name} ({school})"
            else:
                education = highest
        else:
            education = str(edu_field)

        # Location + gender
        location = item.get("location") or item.get("city") or ""
        gender = item.get("gender") or ""

        candidates.append({
            "id": i,
            "raw": item,
            "name": name,
            "skills": skills,
            "years_experience": years,
            "education": education,
            "location": location,
            "gender": gender
        })
    return candidates


# ------------------ API ROUTES ------------------

@app.get("/api/candidates")
def api_candidates():
    return JSONResponse(load_candidates())


@app.get("/api/rank")
def api_rank(required_skills: str = "", top_k: int = 5):
    candidates = load_candidates()
    req = [x.strip().lower() for x in required_skills.split(",") if x.strip()]
    scored = []
    for c in candidates:
        score = 0
        for sk in req:
            if sk and any(sk in s for s in c["skills"]):
                score += 3
        if c["years_experience"]:
            score += min(c["years_experience"], 10)
        edu = c.get("education", "").lower()
        if "master" in edu or "ms" in edu:
            score += 2
        scored.append((score, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = [{"score": s, "candidate": c} for s, c in scored[:int(top_k)]]
    return JSONResponse(top)


SELECTED = []

@app.post("/api/select")
async def api_select(request: Request):
    body = await request.json()
    sel = body.get("selected", [])
    global SELECTED
    SELECTED = sel
    return {"status": "ok", "selected_count": len(SELECTED)}


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ------------------ FRONTEND MOUNT ------------------
# Put this AFTER all API routes
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")