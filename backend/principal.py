from flask import Blueprint, jsonify
from models import Student, Faculty, EvaluationApproval
from decorators import role_required

bp = Blueprint("principal", __name__)

@bp.route("/dashboard", methods=["GET"])
@role_required("PRINCIPAL")
def dashboard():
    return jsonify({
        "total_students": Student.query.count(),
        "internal_faculty": Faculty.query.filter_by(faculty_category="INTERNAL").count(),
        "external_faculty": Faculty.query.filter_by(faculty_category="EXTERNAL").count(),
        "approved": EvaluationApproval.query.filter_by(approval_status="APPROVED").count(),
        "locked": EvaluationApproval.query.filter_by(approval_status="LOCKED").count(),
    })