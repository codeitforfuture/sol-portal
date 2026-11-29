from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db

class UserAccount(db.Model):
    __tablename__ = "user_account"
    user_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_login = db.Column(db.DateTime)

    faculty_profile = db.relationship("Faculty", back_populates="user", uselist=False, cascade="all, delete-orphan")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256")

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

class Faculty(db.Model):
    __tablename__ = "faculty"
    faculty_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user_account.user_id", ondelete="CASCADE"), unique=True, nullable=False)
    faculty_category = db.Column(db.String(20), nullable=False)
    employee_code = db.Column(db.String(50))
    max_active_students = db.Column(db.Integer, default=20, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    user = db.relationship("UserAccount", back_populates="faculty_profile")
    allocations = db.relationship("Allocation", back_populates="faculty")
    marks_records = db.relationship("MarksRecord", back_populates="faculty")

    def active_allocation_count(self) -> int:
        return sum(1 for a in self.allocations if a.is_active)

class AcademicSession(db.Model):
    __tablename__ = "academic_session"
    session_id = db.Column(db.Integer, primary_key=True)
    session_name = db.Column(db.String(50), unique=True, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    students = db.relationship("Student", back_populates="academic_session")

class Programme(db.Model):
    __tablename__ = "programme"
    programme_id = db.Column(db.Integer, primary_key=True)
    programme_name = db.Column(db.String(150), nullable=False)
    programme_code = db.Column(db.String(30))
    students = db.relationship("Student", back_populates="programme")

class Student(db.Model):
    __tablename__ = "student"
    student_id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("academic_session.session_id"), nullable=False, index=True)
    programme_id = db.Column(db.Integer, db.ForeignKey("programme.programme_id"), nullable=False)
    enrollment_no = db.Column(db.String(30), nullable=False, index=True)
    sol_roll_no = db.Column(db.String(30))
    student_name = db.Column(db.String(150), nullable=False)
    upc = db.Column(db.String(30))
    subject_name = db.Column(db.String(150))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    academic_session = db.relationship("AcademicSession", back_populates="students")
    programme = db.relationship("Programme", back_populates="students")
    allocations = db.relationship("Allocation", back_populates="student")
    marks_records = db.relationship("MarksRecord", back_populates="student")
    approval = db.relationship("EvaluationApproval", back_populates="student", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (db.UniqueConstraint("session_id", "enrollment_no", name="uq_student_session_enrollment"),)

    def active_allocation(self, category):
        return next((a for a in self.allocations if a.is_active and a.category == category), None)

    def marks_for(self, category):
        return next((m for m in self.marks_records if m.category == category), None)

    @property
    def both_submitted(self):
        done = {"SUBMITTED", "APPROVED", "LOCKED"}
        i = self.marks_for("INTERNAL")
        e = self.marks_for("EXTERNAL")
        return bool(i and e and i.submission_status in done and e.submission_status in done)

    @property
    def total_marks(self):
        if not self.both_submitted:
            return None
        i = self.marks_for("INTERNAL").marks_value or 0
        e = self.marks_for("EXTERNAL").marks_value or 0
        return float(i) + float(e)

    @property
    def status_label(self):
        if not self.active_allocation("INTERNAL") or not self.active_allocation("EXTERNAL"):
            return "Not Allocated"
        if self.approval and self.approval.approval_status == "LOCKED":
            return "Locked"
        if self.approval and self.approval.approval_status == "APPROVED":
            return "Approved"
        statuses = {(m.submission_status if m else "PENDING") for m in (self.marks_for("INTERNAL"), self.marks_for("EXTERNAL"))}
        if "RETURNED" in statuses:
            return "Returned"
        if self.both_submitted:
            return "Submitted"
        if "DRAFT" in statuses:
            return "Draft"
        return "Pending"

class Allocation(db.Model):
    __tablename__ = "allocation"
    allocation_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.student_id"), nullable=False)
    faculty_id = db.Column(db.Integer, db.ForeignKey("faculty.faculty_id"), nullable=False)
    category = db.Column(db.String(20), nullable=False)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    assigned_by = db.Column(db.Integer, db.ForeignKey("user_account.user_id"))
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    end_date = db.Column(db.DateTime)
    student = db.relationship("Student", back_populates="allocations")
    faculty = db.relationship("Faculty", back_populates="allocations")

class MarksRecord(db.Model):
    __tablename__ = "marks_record"
    marks_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.student_id"), nullable=False)
    faculty_id = db.Column(db.Integer, db.ForeignKey("faculty.faculty_id"), nullable=False)
    category = db.Column(db.String(20), nullable=False)
    marks_value = db.Column(db.Numeric(5, 2))
    submission_status = db.Column(db.String(20), default="DRAFT", nullable=False)
    submitted_at = db.Column(db.DateTime)
    returned_reason = db.Column(db.Text)
    version_no = db.Column(db.Integer, default=1, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    student = db.relationship("Student", back_populates="marks_records")
    faculty = db.relationship("Faculty", back_populates="marks_records")

    __table_args__ = (db.UniqueConstraint("student_id", "category", name="uq_marks_student_category"),)

class EvaluationApproval(db.Model):
    __tablename__ = "evaluation_approval"
    approval_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.student_id"), unique=True, nullable=False)
    approved_by = db.Column(db.Integer, db.ForeignKey("user_account.user_id"))
    approval_status = db.Column(db.String(20), default="PENDING", nullable=False)
    approved_at = db.Column(db.DateTime)
    locked_at = db.Column(db.DateTime)
    student = db.relationship("Student", back_populates="approval")

class AuditLog(db.Model):
    __tablename__ = "audit_log"
    audit_id = db.Column(db.Integer, primary_key=True)
    actor_user_id = db.Column(db.Integer, db.ForeignKey("user_account.user_id"))
    entity_name = db.Column(db.String(50), nullable=False)
    entity_id = db.Column(db.Integer)
    action = db.Column(db.String(50), nullable=False)
    old_value = db.Column(db.Text)
    new_value = db.Column(db.Text)
    changed_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    remarks = db.Column(db.Text)
    actor = db.relationship("UserAccount", foreign_keys=[actor_user_id])