from typing import List, Tuple, Type
from flask.views import MethodView


def get_profiles_views() -> List[Tuple[Type[MethodView], str, str]]:
    """
    Creates Profiles endpoints.
    """
    from src.api.profiles.create_batch_profiles import CreateBatchProfilesPost
    from src.api.profiles.delete_batch_profiles import DeleteBatchProfilesPost
    from src.api.profiles.update_batch_profiles_proxy import UpdateBatchProfilesProxyPost

    return [
        (CreateBatchProfilesPost, "/v1/profiles/kameleo/batch/create/post", "CreateBatchProfilesPost"),
        (DeleteBatchProfilesPost, "/v1/profiles/batch/kameleo/delete/post", "DeleteBatchProfilesPost"),
        (UpdateBatchProfilesProxyPost, "/v1/profiles/batch/kameleo/update/proxy/post", "UpdateBatchProfilesProxyPost"),
    ]


def get_vgg_views() -> List[Tuple[Type[MethodView], str, str]]:
    """
    Creates VGG endpoints.
    """
    from src.api.vgg.vgg_checkout import VGGCheckoutPost
    from src.api.vgg.vgg_login import VGGLoginPost

    return [
        (VGGCheckoutPost, "/v1/vgg/kameleo/checkout/post", "VGGCheckoutPost"),
        (VGGLoginPost, "/v1/vgg/kameleo/login/post", "VGGLoginPost"),
    ]


def get_api_views() -> List[Tuple[Type[MethodView], str, str]]:
    """
    Aggregates all endpoint tuples for app registration.
    """
    return get_profiles_views() + get_vgg_views()

