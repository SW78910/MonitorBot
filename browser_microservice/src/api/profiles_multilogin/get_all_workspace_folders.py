from flask.views import MethodView, request
from pydantic import BaseModel, Field
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.error_handling.custom_errors.api_error_handling import handle_server_errors
from src.core.multilogin_core.multilogin_profile_service import MultiloginProfileService
from src.config import LOG_LEVEL
from src.schemas.pydantic.multilogin.profile_schemas import MLXGetFoldersInWorkspace

log = setup_logger("api.profiles_multilogin.get_workspace_folders", LOG_LEVEL)


class MLXGetWorkspaceFoldersPost(MethodView):
    @handle_server_errors
    def post(self):
        """
        Return folders for a given MLX workspace.
        Returns ClientStatusResponse.to_json() (folders in `extra`).
        """
        data = request.json
        try:
            schema = MLXGetFoldersInWorkspace.model_validate(data)
        except Exception as e:
            log.exception(f"Validation of MLX get_workspace_folders body failed - {e}")
            return {"Error": f"Validation of MLX get_workspace_folders body failed - {e}"}, 404

        svc = MultiloginProfileService()
        resp = svc.get_workspace_folders(schema.workspace_uuid)
        return resp.to_json(), 200
