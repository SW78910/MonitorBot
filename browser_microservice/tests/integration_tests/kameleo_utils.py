from kameleo.local_api_client import KameleoLocalApiClient
from src.config import KAMELEO_HTTP_ENDPOINT


class KameleoUtils:
    def __init__(self, base_uri=f"{KAMELEO_HTTP_ENDPOINT}"):
        """
        Initialize the Kameleo client.
        Takes in base_uri - the base URI for the local API (default: http://localhost:5050)
        """
        self.client = KameleoLocalApiClient(endpoint=base_uri)

    def clean_workspace(self):
        """
        Clean the workspace by stopping and deleting all profiles.
        """
        try:
            profiles = self.client.profile.list_profiles()  
            for profile in profiles:
                self.client.profile.delete_profile(profile.id)
            print(f"Deleted {len(profiles)} profiles successfully.")

        except Exception as e:
            raise RuntimeError(f"Error cleaning workspace: {str(e)}")

    def get_all_profiles(self):
        """
        Get a list of all profiles in the workspace.
        Returns list of profile objects
        """
        try:
            return self.client.profile.list_profiles()

        except Exception as e:
            raise RuntimeError(f"Error fetching profiles: {str(e)}")

    def get_profile_status(self, profile_id):
        """
        Get the status of a given profile.
        Takes in profile_id - The ID of the profile
        Returns status object (e.g., with fields like 'running', 'stopped', etc.)
        """
        try:
            return self.client.profile.get_profile_status(profile_id)

        except Exception as e:
            raise RuntimeError(f"Error fetching profile status: {str(e)}")
