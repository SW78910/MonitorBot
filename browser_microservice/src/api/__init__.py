from typing import List, Tuple, Type
from flask.views import MethodView


def get_profiles_views() -> List[Tuple[Type[MethodView], str, str]]:
    """
    Creates Profiles endpoints (Kameleo + Multilogin).
    """
    # --- Kameleo ---
    from src.api.profiles_kameleo.create_batch_profiles import CreateBatchProfilesPost
    from src.api.profiles_kameleo.delete_batch_profiles import DeleteBatchProfilesPost
    from src.api.profiles_kameleo.update_batch_profiles_proxy import UpdateBatchProfilesProxyPost
    from src.api.profiles_kameleo.get_all_profiles import GetAllProfilesGet
    from src.api.profiles_kameleo.clean_workspace import CleanWorkspacePost
    from src.api.profiles_kameleo.get_profile_statuses import GetProfileStatusesGet

    # --- Multilogin ---
    from src.api.profiles_multilogin.create_batch_profiles import MLXCreateBatchProfilesPost
    from src.api.profiles_multilogin.remove_profiles import MLXRemoveProfilesPost
    from src.api.profiles_multilogin.get_profile_metas import MLXGetProfileMetasPost
    from src.api.profiles_multilogin.search_profiles import MLXSearchProfilesPost
    from src.api.profiles_multilogin.get_user_workspaces import MLXGetUserWorkspacesGet
    from src.api.profiles_multilogin.get_all_workspace_folders import MLXGetWorkspaceFoldersPost
    from src.api.profiles_multilogin.stop_all_profiles import MLXStopAllProfilesPost

    return [
        # --- Kameleo ---
        (CreateBatchProfilesPost, "/v1/profiles/kameleo/batch/create/post", "CreateBatchProfilesPost"),
        (DeleteBatchProfilesPost, "/v1/profiles/kameleo/batch/delete/post", "DeleteBatchProfilesPost"),
        (UpdateBatchProfilesProxyPost, "/v1/profiles/kameleo/batch/update/proxy/post", "UpdateBatchProfilesProxyPost"),
        (GetAllProfilesGet, "/v1/profiles/kameleo/all/get", "GetAllProfilesGet"),
        (CleanWorkspacePost, "/v1/profiles/kameleo/clean/post", "CleanWorkspacePost"),
        (GetProfileStatusesGet, "/v1/profiles/kameleo/statuses/get", "GetProfileStatusesGet"),

        # --- Multilogin ---
        (MLXCreateBatchProfilesPost, "/v1/profiles/multilogin/batch/create/post", "MLXCreateBatchProfilesPost"),
        (MLXRemoveProfilesPost, "/v1/profiles/batch/multilogin/remove/post", "MLXRemoveProfilesPost"),
        (MLXGetProfileMetasPost, "/v1/profiles/multilogin/get/metas/post", "MLXGetProfileMetasPost"),
        (MLXSearchProfilesPost, "/v1/profiles/multilogin/search/post", "MLXSearchProfilesPost"),
        (MLXGetUserWorkspacesGet, "/v1/profiles/multilogin/workspaces/get", "MLXGetUserWorkspacesGet"),
        (MLXGetWorkspaceFoldersPost, "/v1/profiles/multilogin/workspaces/folders/post", "MLXGetWorkspaceFoldersPost"),
        (MLXStopAllProfilesPost, "/v1/profiles/multilogin/stop_all/post", "MLXStopAllProfilesPost"),
    ]


def get_vgg_views() -> List[Tuple[Type[MethodView], str, str]]:
    """
    Creates VGG endpoints (Kameleo + Multilogin).
    """
    # --- Kameleo ---
    from src.api.vgg_kameleo.vgg_checkout import VGGCheckoutPost
    from src.api.vgg_kameleo.vgg_login import VGGLoginPost

    # --- Multilogin ---
    from src.api.vgg_multilogin.vgg_checkout import MLXVGGCheckoutPost
    from src.api.vgg_multilogin.vgg_login import MLXVGGLoginPost

    return [
        # --- Kameleo ---
        (VGGCheckoutPost, "/v1/vgg/kameleo/checkout/post", "VGGCheckoutPost"),
        (VGGLoginPost, "/v1/vgg/kameleo/login/post", "VGGLoginPost"),

        # --- Multilogin ---
        (MLXVGGCheckoutPost, "/v1/vgg/multilogin/checkout/post", "MLXVGGCheckoutPost"),
        (MLXVGGLoginPost, "/v1/vgg/multilogin/login/post", "MLXVGGLoginPost"),
    ]


def get_api_views() -> List[Tuple[Type[MethodView], str, str]]:
    """
    Aggregates all endpoint tuples for app registration.
    """
    return get_profiles_views() + get_vgg_views()
