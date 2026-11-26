from flask_login import current_user

from extensions import db
from models import AuditLog


def record_audit(action, entity_type, entity_id, metadata=None):
    actor_id = current_user.id if current_user.is_authenticated else None
    entry = AuditLog(
        actor_user_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        metadata_json=metadata or {},
    )
    db.session.add(entry)
    return entry
