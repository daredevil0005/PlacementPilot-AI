from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(254), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    analyses = db.relationship("JobAnalysis", back_populates="user", cascade="all, delete-orphan")
    skills = db.relationship("StudentSkill", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class JobAnalysis(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    company = db.Column(db.String(160), nullable=True)
    description = db.Column(db.Text, nullable=False)
    required_skills = db.Column(db.JSON, nullable=False, default=list)
    qualifications = db.Column(db.JSON, nullable=False, default=list)
    experience = db.Column(db.String(240), nullable=True)
    matched_skills = db.Column(db.JSON, nullable=False, default=list)
    missing_skills = db.Column(db.JSON, nullable=False, default=list)
    readiness_score = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    user = db.relationship("User", back_populates="analyses")
    roadmap = db.relationship("LearningRoadmap", back_populates="analysis", uselist=False, cascade="all, delete-orphan")
    interview_prep = db.relationship("InterviewPrep", back_populates="analysis", uselist=False, cascade="all, delete-orphan")
    progress = db.relationship("SkillProgress", back_populates="analysis", cascade="all, delete-orphan")


class StudentSkill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    normalized_name = db.Column(db.String(80), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    user = db.relationship("User", back_populates="skills")
    __table_args__ = (db.UniqueConstraint("user_id", "normalized_name", name="uq_student_skill"),)


class LearningRoadmap(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    analysis_id = db.Column(db.Integer, db.ForeignKey("job_analysis.id", ondelete="CASCADE"), nullable=False, unique=True)
    items = db.Column(db.JSON, nullable=False, default=list)
    source = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    analysis = db.relationship("JobAnalysis", back_populates="roadmap")


class InterviewPrep(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    analysis_id = db.Column(db.Integer, db.ForeignKey("job_analysis.id", ondelete="CASCADE"), nullable=False, unique=True)
    questions = db.Column(db.JSON, nullable=False, default=list)
    source = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    analysis = db.relationship("JobAnalysis", back_populates="interview_prep")


class SkillProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    analysis_id = db.Column(db.Integer, db.ForeignKey("job_analysis.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = db.Column(db.String(80), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="to_learn")
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    analysis = db.relationship("JobAnalysis", back_populates="progress")
    __table_args__ = (db.UniqueConstraint("analysis_id", "skill_name", name="uq_analysis_progress_skill"), db.CheckConstraint("status IN ('to_learn', 'learning', 'completed')", name="ck_progress_status"))
