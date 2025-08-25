from flask.views import MethodView, request
from error_handling.logging.logging_config import setup_logger
from core.kameleo_service import KameleoService

log = setup_logger("api.profiles.list")

class ProfilesListGet(MethodView):
    def get(self):
        """
        List profiles with lightweight details.
        """
        svc = KameleoService()
        profiles = svc.list_profiles()
        items = []
        for p in profiles:
            st = getattr(p, "status", None)
            items.append({
                "id": p.id,
                "name": p.name,
                "state": getattr(st, "lifetime_state", None) if st else None,
            })
        log.info("Listed profiles", extra={"count": len(items)})
        return {"profiles": items, "count": len(items)}, 200
