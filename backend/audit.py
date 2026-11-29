from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from extensions import db
from models import AuditLog

def log_action(action, entity_name, entity_id=None, old_value=None, new_value=None, remarks=None, actor_user_id=None):
    if actor_user_id is None:
        try:
            verify_jwt_in_request(optional=True)
            ident = get_jwt_identity()
            if ident is not None:
                actor_user_id = int(ident)
        except Exception:
            pass
    entry = AuditLog(
        actor_user_id=actor_user_id, entity_name=entity_name, entity_id=entity_id,
        action=action, old_value=str(old_value) if old_value is not None else None,
        new_value=str(new_value) if new_value is not None else None, remarks=remarks,
    )
    db.session.add(entry)
    return entry