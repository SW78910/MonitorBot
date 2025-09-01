from typing import List, Tuple, Type
from flask.views import MethodView


def get_profiles_views() -> List[Tuple[Type[MethodView], str, str]]:
    """
    Creates Profiles endpoints.
    """
    from api.profiles.create_batch_profiles import CreateBatchProfilesPost
    from api.profiles.delete_batch_profiles import DeleteBatchProfilesPost
    from api.profiles.update_batch_profiles_proxy import UpdateBatchProfilesProxyPost

    return [
        (CreateBatchProfilesPost, "/v1/profiles/batch/create/post", "CreateBatchProfilesPost"),
        (DeleteBatchProfilesPost, "/v1/profiles/batch/delete/post", "DeleteBatchProfilesPost"),
        (UpdateBatchProfilesProxyPost, "/v1/profiles/batch/update/proxy/post", "UpdateBatchProfilesProxyPost"),
    ]


def get_vgg_views() -> List[Tuple[Type[MethodView], str, str]]:
    """
    Creates VGG endpoints.
    """
    from api.vgg.vgg_checkout import VGGCheckoutPost
    from api.vgg.vgg_login import VGGLoginPost

    return [
        (VGGCheckoutPost, "/v1/vgg/checkout/post", "VGGCheckoutPost"),
        (VGGLoginPost, "/v1/vgg/login/post", "VGGLoginPost"),
    ]


def get_all_views() -> List[Tuple[Type[MethodView], str, str]]:
    """
    Aggregates all endpoint tuples for app registration.
    """
    return get_profiles_views() + get_vgg_views()

