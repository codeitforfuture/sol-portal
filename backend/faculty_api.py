from datetime import datetime
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from extensions import db
from models import Faculty, Allocation, MarksRecord
from decorators import role_required
from audit import log_action

bp = Blueprint("faculty", __name__)

def _my_faculty():
    uid = int(get_jwt_identity())
    return Faculty.query.filter_by(user_id=uid).first()

@bp.route("/dashboard", methods=["GET"])
@role_required("INTERNAL", "EXTERNAL")
def dashboard():
    fac = _my_faculty()
    if not fac: return jsonify({"error": "Faculty profile not found"}), 404

    active_allocs = [a for a in fac.allocations if a.is_active]
    active_ids = {a.student_id for a in active_allocs}
    relevant_marks = [m for m in fac.marks_records if m.student_id in active_ids]

    submitted = sum(1 for m in relevant_marks if m.submission_status in ("SUBMITTED", "APPROVED", "LOCKED"))
    drafts = sum(1 for m in relevant_marks if m.submission_status == "DRAFT")
    returned = sum(1 for m in relevant_marks if m.submission_status == "RETURNED")

    return jsonify({
        "category": fac.faculty_category, "total_allocated": len(active_allocs),
        "marks_submitted": submitted, "draft_records": drafts,
        "returned_records": returned, "max_capacity": fac.max_active_students,
    })

@bp.route("/students", methods=["GET"])
@role_required("INTERNAL", "EXTERNAL")
def my_students():
    fac = _my_faculty()
    if not fac: return jsonify([])

    allocs = Allocation.query.filter_by(faculty_id=fac.faculty_id, is_active=True).all()
    out = []
    for a in allocs:
        s = a.student
        if not s: continue
        marks = s.marks_for(fac.faculty_category)
        out.append({
            "student_id": s.student_id, "student_name": s.student_name, "enrollment_no": s.enrollment_no,
            "programme": s.programme.programme_name if s.programme else None, "upc": s.upc,
            "marks_value": float(marks.marks_value) if marks and marks.marks_value is not None else None,
            "status": marks.submission_status if marks else "PENDING",
            "returned_reason": marks.returned_reason if marks else None
        })
    return jsonify(out)

@bp.route("/marks/<int:student_id>", methods=["POST"])
@role_required("INTERNAL", "EXTERNAL")
def save_marks(student_id):
    fac = _my_faculty()
    if not fac: return jsonify({"error": "Faculty not found"}), 404

    alloc = Allocation.query.filter_by(student_id=student_id, faculty_id=fac.faculty_id, category=fac.faculty_category, is_active=True).first()
    if not alloc: return jsonify({"error": "Student not allocated to you"}), 403

    data = request.get_json()
    marks_val = data.get("marks_value")
    action = data.get("action") # "DRAFT" or "SUBMIT"

    if action not in ["DRAFT", "SUBMIT"]: return jsonify({"error": "Invalid action"}), 400

    if marks_val is not None and marks_val != "":
        try: marks_val = float(marks_val)
        except ValueError: return jsonify({"error": "Invalid marks value"}), 400
            
        max_allowed = 300 if fac.faculty_category == "INTERNAL" else 100
        if marks_val < 0 or marks_val > max_allowed:
            return jsonify({"error": f"Marks must be between 0 and {max_allowed}"}), 400
    elif action == "SUBMIT":
         return jsonify({"error": "Marks value required to submit"}), 400
    else:
        marks_val = None

    record = MarksRecord.query.filter_by(student_id=student_id, category=fac.faculty_category).first()
    if not record:
        record = MarksRecord(student_id=student_id, faculty_id=fac.faculty_id, category=fac.faculty_category)
        db.session.add(record)
        
    if record.submission_status in ["APPROVED", "LOCKED"]:
        return jsonify({"error": "Cannot edit approved or locked marks"}), 403

    record.marks_value = marks_val
    if action == "SUBMIT":
        record.submission_status = "SUBMITTED"
        record.submitted_at = datetime.utcnow()
    else:
        if record.submission_status != "SUBMITTED": 
            record.submission_status = "DRAFT"
        
    log_action(f"MARKS_{action}", "MarksRecord", record.marks_id, new_value=str(marks_val))
    db.session.commit()
    return jsonify({"message": "Marks saved successfully"})