import io
import openpyxl
from datetime import date
from flask import Blueprint, jsonify, request, send_file
from sqlalchemy import exists, and_
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from extensions import db
from models import (
    Student, Faculty, Allocation, MarksRecord, 
    EvaluationApproval, AcademicSession, Programme, UserAccount, AuditLog
)
from decorators import role_required
from audit import log_action

bp = Blueprint("admin", __name__)

SUBMITTED_STATES = ["SUBMITTED", "APPROVED", "LOCKED"]
PENDING_STATES = ["DRAFT", "RETURNED", "REOPENED"]

# ==========================================
# DASHBOARD
# ==========================================
@bp.route("/dashboard", methods=["GET"])
@role_required("TIC")
def dashboard():
    total_students = Student.query.count()
    total_internal = Faculty.query.filter_by(faculty_category="INTERNAL").count()
    total_external = Faculty.query.filter_by(faculty_category="EXTERNAL").count()
    internal_alloc = Allocation.query.filter_by(category="INTERNAL", is_active=True).count()
    external_alloc = Allocation.query.filter_by(category="EXTERNAL", is_active=True).count()

    pending_internal = MarksRecord.query.filter(MarksRecord.category == "INTERNAL", MarksRecord.submission_status.in_(PENDING_STATES)).count()
    pending_external = MarksRecord.query.filter(MarksRecord.category == "EXTERNAL", MarksRecord.submission_status.in_(PENDING_STATES)).count()

    internal_ok = exists().where(and_(MarksRecord.student_id == Student.student_id, MarksRecord.category == "INTERNAL", MarksRecord.submission_status.in_(SUBMITTED_STATES)))
    external_ok = exists().where(and_(MarksRecord.student_id == Student.student_id, MarksRecord.category == "EXTERNAL", MarksRecord.submission_status.in_(SUBMITTED_STATES)))
    both_submitted = Student.query.filter(internal_ok, external_ok).count()

    approved = EvaluationApproval.query.filter_by(approval_status="APPROVED").count()
    locked = EvaluationApproval.query.filter_by(approval_status="LOCKED").count()

    return jsonify({
        "total_students": total_students, "total_internal_faculty": total_internal, "total_external_faculty": total_external,
        "internal_allocations": internal_alloc, "external_allocations": external_alloc,
        "students_without_internal": total_students - internal_alloc, "students_without_external": total_students - external_alloc,
        "pending_internal_marks": pending_internal, "pending_external_marks": pending_external,
        "both_submitted": both_submitted, "approved_evaluations": approved, "locked_evaluations": locked,
    })

# ==========================================
# ACADEMIC SESSIONS
# ==========================================
@bp.route("/sessions", methods=["GET"])
@role_required("TIC")
def get_sessions():
    sessions = AcademicSession.query.order_by(AcademicSession.start_date.desc()).all()
    return jsonify([{
        "session_id": s.session_id, "session_name": s.session_name,
        "start_date": s.start_date.isoformat(), "end_date": s.end_date.isoformat(),
        "is_active": s.is_active
    } for s in sessions])

@bp.route("/sessions", methods=["POST"])
@role_required("TIC")
def create_session():
    data = request.get_json()
    name = data.get("session_name")
    start = date.fromisoformat(data.get("start_date"))
    end = date.fromisoformat(data.get("end_date"))
    
    if AcademicSession.query.filter_by(session_name=name).first():
        return jsonify({"error": "Session name already exists"}), 400
        
    s = AcademicSession(session_name=name, start_date=start, end_date=end, is_active=True)
    db.session.add(s)
    log_action("SESSION_CREATED", "AcademicSession", None, new_value=name)
    db.session.commit()
    return jsonify({"message": "Session created"}), 201

# ==========================================
# STUDENTS
# ==========================================
@bp.route("/students", methods=["GET"])
@role_required("TIC")
def list_students():
    students = Student.query.order_by(Student.student_name).all()
    out = []
    for s in students:
        out.append({
            "student_id": s.student_id, "student_name": s.student_name, "enrollment_no": s.enrollment_no,
            "sol_roll_no": s.sol_roll_no, "programme": s.programme.programme_name if s.programme else None,
            "programme_code": s.programme.programme_code if s.programme else None,
            "upc": s.upc, "subject_name": s.subject_name, "status": s.status_label, "total_marks": s.total_marks,
        })
    return jsonify(out)

@bp.route("/students", methods=["POST"])
@role_required("TIC")
def create_student():
    data = request.get_json()
    session = AcademicSession.query.filter_by(is_active=True).first()
    prog = Programme.query.filter_by(programme_code=data.get("programme_code")).first()
    
    if not prog: return jsonify({"error": "Invalid programme code"}), 400
    if Student.query.filter_by(enrollment_no=data.get("enrollment_no"), session_id=session.session_id).first():
        return jsonify({"error": "Enrollment number already exists"}), 400

    s = Student(
        session_id=session.session_id, programme_id=prog.programme_id,
        enrollment_no=data.get("enrollment_no"), sol_roll_no=data.get("sol_roll_no"),
        student_name=data.get("student_name"), upc=data.get("upc"), subject_name=data.get("subject_name")
    )
    db.session.add(s)
    log_action("STUDENT_CREATED", "Student", None, new_value=s.student_name)
    db.session.commit()
    return jsonify({"message": "Student added successfully"}), 201

@bp.route("/students/template", methods=["GET"])
@role_required("TIC")
def download_template():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Student Name", "Enrollment No", "SOL Roll No", "Programme Code", "UPC", "Subject Name"])
    ws.append(["John Doe", "ENR999", "SOL999", "BAE", "UPC-ENG-401", "Dissertation"])
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return send_file(stream, download_name="student_import_template.xlsx", as_attachment=True)

@bp.route("/students/import-preview", methods=["POST"])
@role_required("TIC")
def preview_import():
    if 'file' not in request.files: return jsonify({"error": "No file"}), 400
    file = request.files['file']
    try:
        wb = openpyxl.load_workbook(file, data_only=True)
        ws = wb.active
    except Exception: return jsonify({"error": "Invalid Excel file"}), 400

    session = AcademicSession.query.filter_by(is_active=True).first()
    preview = []
    seen_enrollments = set()
    for idx, row in enumerate(list(ws.iter_rows(values_only=True))[1:], start=2):
        if not row or not any(row): continue
        name = str(row[0]).strip() if row[0] else ""
        enroll = str(row[1]).strip() if row[1] else ""
        roll = str(row[2]).strip() if row[2] else ""
        prog_code = str(row[3]).strip() if row[3] else ""
        upc = str(row[4]).strip() if row[4] else ""
        subject = str(row[5]).strip() if row[5] else ""

        errors = []
        if not name: errors.append("Name required")
        if not enroll: errors.append("Enrollment required")
        if enroll in seen_enrollments: errors.append("Duplicate in file")
        if enroll: seen_enrollments.add(enroll)
        if enroll and Student.query.filter_by(enrollment_no=enroll, session_id=session.session_id).first(): errors.append("Exists in DB")
        if not Programme.query.filter_by(programme_code=prog_code).first(): errors.append(f"Programme '{prog_code}' not found")

        preview.append({"row": idx, "name": name, "enrollment_no": enroll, "roll": roll, "programme_code": prog_code, "upc": upc, "subject": subject, "is_valid": len(errors) == 0, "errors": errors})
    return jsonify({"rows": preview})

@bp.route("/students/import-commit", methods=["POST"])
@role_required("TIC")
def commit_import():
    data = request.get_json()
    session = AcademicSession.query.filter_by(is_active=True).first()
    saved = 0
    for r in data.get("rows", []):
        if not r.get("is_valid"): continue
        prog = Programme.query.filter_by(programme_code=r["programme_code"]).first()
        if not prog: continue
        if Student.query.filter_by(enrollment_no=r["enrollment_no"], session_id=session.session_id).first(): continue
        db.session.add(Student(session_id=session.session_id, programme_id=prog.programme_id, enrollment_no=r["enrollment_no"], sol_roll_no=r["roll"], student_name=r["name"], upc=r["upc"], subject_name=r["subject"]))
        saved += 1
    log_action("BULK_STUDENT_IMPORT", "Student", None, new_value=f"Imported {saved} students")
    db.session.commit()
    return jsonify({"message": f"Successfully imported {saved} students."})

# ==========================================
# FACULTY
# ==========================================
@bp.route("/faculty", methods=["GET"])
@role_required("TIC")
def list_faculty():
    rows = Faculty.query.all()
    return jsonify([{
        "faculty_id": f.faculty_id, "name": f.user.full_name, "email": f.user.email,
        "category": f.faculty_category, "active_allocations": f.active_allocation_count(),
        "max_active_students": f.max_active_students, "is_active": f.user.is_active,
    } for f in rows])

@bp.route("/faculty", methods=["POST"])
@role_required("TIC")
def create_faculty():
    data = request.get_json()
    if UserAccount.query.filter_by(email=data.get("email")).first(): return jsonify({"error": "Email exists"}), 400
    user = UserAccount(full_name=data.get("name"), email=data.get("email"), role=data.get("category"), is_active=True)
    user.set_password(data.get("password"))
    db.session.add(user)
    db.session.flush()
    db.session.add(Faculty(user_id=user.user_id, faculty_category=data.get("category")))
    log_action("FACULTY_CREATED", "Faculty", None, new_value=user.full_name)
    db.session.commit()
    return jsonify({"message": "Faculty registered"}), 201

@bp.route("/faculty/<int:faculty_id>/toggle", methods=["PUT"])
@role_required("TIC")
def toggle_faculty(faculty_id):
    fac = db.session.get(Faculty, faculty_id)
    fac.user.is_active = not fac.user.is_active
    db.session.commit()
    return jsonify({"message": "Status toggled"})

# ==========================================
# ALLOCATIONS
# ==========================================
@bp.route("/allocations", methods=["GET"])
@role_required("TIC")
def get_allocations():
    students = Student.query.order_by(Student.student_name).all()
    return jsonify([{
        "student_id": s.student_id, "student_name": s.student_name, "enrollment_no": s.enrollment_no,
        "internal_faculty_id": s.active_allocation("INTERNAL").faculty_id if s.active_allocation("INTERNAL") else None,
        "external_faculty_id": s.active_allocation("EXTERNAL").faculty_id if s.active_allocation("EXTERNAL") else None,
    } for s in students])

@bp.route("/allocate", methods=["POST"])
@role_required("TIC")
def allocate_student():
    data = request.get_json()
    student_id, category, faculty_id = data.get("student_id"), data.get("category"), data.get("faculty_id")
    student = db.session.get(Student, student_id)
    current_alloc = student.active_allocation(category)
    
    if not faculty_id:
        if current_alloc:
            current_alloc.is_active = False
            current_alloc.end_date = db.func.now()
            db.session.commit()
        return jsonify({"message": "Unallocated"})

    faculty = db.session.get(Faculty, faculty_id)
    if current_alloc and current_alloc.faculty_id == faculty_id: return jsonify({"message": "Already allocated"})
    if faculty.active_allocation_count() >= faculty.max_active_students:
        return jsonify({"error": f"Capacity full ({faculty.max_active_students})"}), 400

    if current_alloc:
        current_alloc.is_active = False
        current_alloc.end_date = db.func.now()

    db.session.add(Allocation(student_id=student_id, faculty_id=faculty_id, category=category, assigned_by=1, is_active=True))
    log_action("ALLOCATION", "Student", student_id)
    db.session.commit()
    return jsonify({"message": "Allocated"})

# ==========================================
# REVIEWS
# ==========================================
@bp.route("/reviews", methods=["GET"])
@role_required("TIC")
def list_reviews():
    students = Student.query.all()
    out = []
    for s in students:
        int_m = s.marks_for("INTERNAL")
        ext_m = s.marks_for("EXTERNAL")
        int_ok = int_m and int_m.submission_status in SUBMITTED_STATES + ["RETURNED"]
        ext_ok = ext_m and ext_m.submission_status in SUBMITTED_STATES + ["RETURNED"]
        if not (int_ok or ext_ok): continue
        out.append({
            "student_id": s.student_id, "student_name": s.student_name, "enrollment_no": s.enrollment_no,
            "internal_marks": float(int_m.marks_value) if int_m and int_m.marks_value is not None else None,
            "internal_status": int_m.submission_status if int_m else "PENDING",
            "external_marks": float(ext_m.marks_value) if ext_m and ext_m.marks_value is not None else None,
            "external_status": ext_m.submission_status if ext_m else "PENDING",
            "total": s.total_marks, "overall_status": s.status_label
        })
    return jsonify(out)

@bp.route("/review/<int:student_id>", methods=["POST"])
@role_required("TIC")
def process_review(student_id):
    data = request.get_json()
    action, reason = data.get("action"), data.get("reason", "").strip()
    student = db.session.get(Student, student_id)
    int_m, ext_m = student.marks_for("INTERNAL"), student.marks_for("EXTERNAL")

    if action == "APPROVE":
        if not student.both_submitted: return jsonify({"error": "Not both submitted"}), 400
        if not student.approval: student.approval = EvaluationApproval(student_id=student_id)
        student.approval.approval_status = "LOCKED"
        student.approval.approved_at = db.func.now()
        student.approval.locked_at = db.func.now()
        student.approval.approved_by = 1
        if int_m: int_m.submission_status = "LOCKED"
        if ext_m: ext_m.submission_status = "LOCKED"
    elif action.startswith("RETURN") or action.startswith("REOPEN"):
        if not reason: return jsonify({"error": "Reason required"}), 400
        target_m = int_m if "INTERNAL" in action else ext_m
        if action.startswith("RETURN"): target_m.submission_status = "RETURNED"
        else: target_m.submission_status = "REOPENED"
        target_m.returned_reason = reason
        if student.approval: student.approval.approval_status = "PENDING"
    
    db.session.commit()
    return jsonify({"message": "Processed"})

# ==========================================
# AUDIT LOGS
# ==========================================
@bp.route("/audit-logs", methods=["GET"])
@role_required("TIC")
def get_audit_logs():
    logs = AuditLog.query.order_by(AuditLog.changed_at.desc()).limit(100).all()
    return jsonify([{
        "id": l.audit_id, "actor": l.actor.full_name if l.actor else "System",
        "action": l.action, "entity": l.entity_name, "remarks": l.remarks,
        "time": l.changed_at.strftime("%Y-%m-%d %H:%M:%S")
    } for l in logs])

# ==========================================
# REPORTS (EXCEL & PDF)
# ==========================================
@bp.route("/reports/excel", methods=["GET"])
@role_required("TIC")
def download_excel_report():
    students = Student.query.order_by(Student.student_name).all()
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Enrollment", "Name", "Programme", "Internal Faculty", "Internal Marks", "External Faculty", "External Marks", "Total", "Status"])
    
    for s in students:
        int_alloc = s.active_allocation("INTERNAL")
        ext_alloc = s.active_allocation("EXTERNAL")
        int_m = s.marks_for("INTERNAL")
        ext_m = s.marks_for("EXTERNAL")
        
        ws.append([
            s.enrollment_no, s.student_name, s.programme.programme_name if s.programme else "",
            int_alloc.faculty.user.full_name if int_alloc else "Unallocated", float(int_m.marks_value) if int_m and int_m.marks_value else "",
            ext_alloc.faculty.user.full_name if ext_alloc else "Unallocated", float(ext_m.marks_value) if ext_m and ext_m.marks_value else "",
            s.total_marks or "", s.status_label
        ])
    
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    log_action("REPORT_EXPORT_EXCEL", "Report")
    db.session.commit()
    return send_file(stream, download_name="consolidated_report.xlsx", as_attachment=True)

@bp.route("/reports/pdf", methods=["GET"])
@role_required("TIC")
def download_pdf_report():
    students = Student.query.order_by(Student.student_name).all()
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()
    
    elements.append(Paragraph("SOL Dissertation Consolidated Report", styles['Title']))
    
    data = [["Enrollment", "Name", "Internal", "External", "Total", "Status"]]
    for s in students:
        int_m = s.marks_for("INTERNAL")
        ext_m = s.marks_for("EXTERNAL")
        data.append([
            s.enrollment_no, s.student_name,
            str(float(int_m.marks_value)) if int_m and int_m.marks_value else "-",
            str(float(ext_m.marks_value)) if ext_m and ext_m.marks_value else "-",
            str(s.total_marks) if s.total_marks else "-",
            s.status_label
        ])
    
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.navy),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(table)
    doc.build(elements)
    
    buffer.seek(0)
    log_action("REPORT_EXPORT_PDF", "Report")
    db.session.commit()
    return send_file(buffer, download_name="consolidated_report.pdf", as_attachment=True)

@bp.route("/reports/faculty-excel", methods=["GET"])
@role_required("TIC")
def download_faculty_excel():
    faculties = Faculty.query.all()
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Faculty Name", "Category", "Allocated Students", "Evaluated", "Pending"])
    
    for f in faculties:
        allocs = [a for a in f.allocations if a.is_active]
        evaluated = sum(1 for a in allocs if a.student.marks_for(f.faculty_category) and a.student.marks_for(f.faculty_category).submission_status in ["SUBMITTED", "APPROVED", "LOCKED"])
        pending = len(allocs) - evaluated
        ws.append([f.user.full_name, f.faculty_category, len(allocs), evaluated, pending])
        
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return send_file(stream, download_name="faculty_report.xlsx", as_attachment=True)

@bp.route("/reports/pending-excel", methods=["GET"])
@role_required("TIC")
def download_pending_excel():
    students = Student.query.all()
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Student Name", "Enrollment", "Internal Status", "External Status"])
    
    for s in students:
        int_m = s.marks_for("INTERNAL")
        ext_m = s.marks_for("EXTERNAL")
        i_stat = int_m.submission_status if int_m else "PENDING"
        e_stat = ext_m.submission_status if ext_m else "PENDING"
        
        if i_stat not in ["SUBMITTED", "APPROVED", "LOCKED"] or e_stat not in ["SUBMITTED", "APPROVED", "LOCKED"]:
            ws.append([s.student_name, s.enrollment_no, i_stat, e_stat])
            
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return send_file(stream, download_name="pending_report.xlsx", as_attachment=True)