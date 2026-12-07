import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from .. import limiter
from ..extensions import db
from ..models import InterviewPrep, JobAnalysis, LearningRoadmap, SkillProgress, StudentSkill
from ..services.analysis import compare_skills, extract_experience, extract_qualifications, extract_skills
from ..services.ai import interview_questions, roadmap

main_bp = Blueprint("main", __name__)
MAX_DESCRIPTION = 12000


@main_bp.get("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return render_template("index.html")


@main_bp.get("/dashboard")
@login_required
def dashboard():
    analyses = JobAnalysis.query.filter_by(user_id=current_user.id).order_by(JobAnalysis.created_at.desc()).limit(6).all()
    total = JobAnalysis.query.filter_by(user_id=current_user.id).count()
    avg = db.session.query(func.avg(JobAnalysis.readiness_score)).filter_by(user_id=current_user.id).scalar()
    skills = StudentSkill.query.filter_by(user_id=current_user.id).order_by(StudentSkill.name).all()
    active = SkillProgress.query.join(JobAnalysis).filter(JobAnalysis.user_id == current_user.id, SkillProgress.status == "learning").count()
    completed = SkillProgress.query.join(JobAnalysis).filter(JobAnalysis.user_id == current_user.id, SkillProgress.status == "completed").count()
    return render_template("dashboard.html", analyses=analyses, total=total, avg=round(avg or 0), skills=skills, active=active, completed=completed)


@main_bp.route("/analyze", methods=["GET", "POST"])
@login_required
@limiter.limit("10 per minute")
def analyze():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        company = request.form.get("company", "").strip()[:160]
        description = request.form.get("description", "").strip()
        raw_skills = request.form.get("skills", "")[:2000]
        if not title or len(title) > 160:
            flash("Add a role title (up to 160 characters).", "danger")
        elif not 100 <= len(description) <= MAX_DESCRIPTION:
            flash("Paste a job description between 100 and 12,000 characters.", "danger")
        else:
            student_skills = list(dict.fromkeys(s.strip()[:80] for s in re.split(r"[,\n;]", raw_skills) if s.strip()))
            known = {s.normalized_name for s in StudentSkill.query.filter_by(user_id=current_user.id).all()}
            for skill in student_skills:
                norm = skill.casefold()
                if norm not in known:
                    db.session.add(StudentSkill(user_id=current_user.id, name=skill, normalized_name=norm))
            db.session.flush()
            required = extract_skills(description)
            matched, missing, score = compare_skills(required, student_skills)
            analysis = JobAnalysis(user_id=current_user.id, title=title, company=company or None, description=description, required_skills=required, qualifications=extract_qualifications(description), experience=extract_experience(description), matched_skills=matched, missing_skills=missing, readiness_score=score)
            db.session.add(analysis)
            db.session.flush()
            for skill in missing:
                db.session.add(SkillProgress(analysis_id=analysis.id, skill_name=skill, status="to_learn"))
            db.session.commit()
            flash("Job analysis saved. Your score counts matched listed skills divided by all detected required skills.", "success")
            return redirect(url_for("main.analysis_detail", analysis_id=analysis.id))
    return render_template("analyze.html", max_description=MAX_DESCRIPTION)


@main_bp.get("/analysis/<int:analysis_id>")
@login_required
def analysis_detail(analysis_id):
    analysis = JobAnalysis.query.filter_by(id=analysis_id, user_id=current_user.id).first_or_404()
    progress = SkillProgress.query.join(JobAnalysis).filter(JobAnalysis.id == analysis.id, JobAnalysis.user_id == current_user.id).order_by(SkillProgress.skill_name).all()
    return render_template("analysis.html", analysis=analysis, progress=progress)


@main_bp.post("/analysis/<int:analysis_id>/roadmap")
@login_required
@limiter.limit("10 per minute")
def generate_roadmap(analysis_id):
    analysis = JobAnalysis.query.filter_by(id=analysis_id, user_id=current_user.id).first_or_404()
    try:
        items, source = roadmap(analysis.title, analysis.missing_skills or [])
        record = analysis.roadmap or LearningRoadmap(analysis_id=analysis.id)
        record.items, record.source = items, source
        db.session.add(record)
        db.session.commit()
        flash("Learning roadmap generated." if source == "gemini" else "Rule-based roadmap generated (Gemini unavailable or not configured).", "success" if source == "gemini" else "info")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Could not save the roadmap. Check the database connection and try again.", "danger")
    return redirect(url_for("main.analysis_detail", analysis_id=analysis.id) + "#roadmap")


@main_bp.post("/analysis/<int:analysis_id>/interview")
@login_required
@limiter.limit("10 per minute")
def generate_interview(analysis_id):
    analysis = JobAnalysis.query.filter_by(id=analysis_id, user_id=current_user.id).first_or_404()
    try:
        questions, source = interview_questions(analysis.title, analysis.description, analysis.missing_skills or [])
        record = analysis.interview_prep or InterviewPrep(analysis_id=analysis.id)
        record.questions, record.source = questions, source
        db.session.add(record)
        db.session.commit()
        flash("Interview practice generated." if source == "gemini" else "Rule-based interview practice generated (Gemini unavailable or not configured).", "success" if source == "gemini" else "info")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Could not save interview practice. Check the database connection and try again.", "danger")
    return redirect(url_for("main.analysis_detail", analysis_id=analysis.id) + "#interview")


@main_bp.post("/progress/<int:progress_id>")
@login_required
def update_progress(progress_id):
    progress = SkillProgress.query.join(JobAnalysis).filter(SkillProgress.id == progress_id, JobAnalysis.user_id == current_user.id).first_or_404()
    status = request.form.get("status")
    if status not in {"to_learn", "learning", "completed"}:
        flash("Choose a valid progress status.", "danger")
    else:
        progress.status = status
        db.session.commit()
        flash(f"Progress updated for {progress.skill_name}.", "success")
    return redirect(url_for("main.analysis_detail", analysis_id=progress.analysis_id) + "#progress")
