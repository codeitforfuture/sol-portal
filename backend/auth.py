from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from extensions import db
from models import UserAccount
from audit import log_action

bp = Blueprint("auth", __name__)

@bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = UserAccount.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        log_action("LOGIN_FAILED", "UserAccount", None, remarks=f"Failed login attempt for {email}")
        db.session.commit()
        return jsonify({"error": "Invalid email or password"}), 401
    if not user.is_active:
        return jsonify({"error": "Account is deactivated"}), 403

    token = create_access_token(identity=str(user.user_id), additional_claims={"role": user.role, "name": user.full_name})
    user.last_login = datetime.utcnow()
    log_action("LOGIN", "UserAccount", user.user_id, remarks=f"IP {request.remote_addr}", actor_user_id=user.user_id)
    db.session.commit()

    return jsonify({
        "access_token": token,
        "user": {"user_id": user.user_id, "full_name": user.full_name, "email": user.email, "role": user.role},
    })

@bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    uid = int(get_jwt_identity())
    user = db.session.get(UserAccount, uid)
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({"user_id": user.user_id, "full_name": user.full_name, "email": user.email, "role": user.role, "is_active": user.is_active})