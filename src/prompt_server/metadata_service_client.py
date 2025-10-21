import requests
from typing import Optional, Dict, Any
from config_handler import ConfigHandler


class MetadataServiceClient:
    """
    Client for interacting with the Metadata Service API.

    This class handles authentication and provides methods to interact with the
    Metadata Service API endpoints.

    Attributes:
        config_path (str): Path to the configuration file
        config (ConfigHandler): Configuration handler instance
        bearer_token (str): Current authentication token
        headers (Dict[str, str]): HTTP headers for API requests
    """

    def __init__(self, config_path: str = "config_api.yaml") -> None:
        """
        Initialize the MetadataServiceClient.

        Args:
            config_path (str): Path to the configuration file. Defaults to "config_api.yaml".
        """
        self.config_path = config_path
        self.config = ConfigHandler(config_path=self.config_path)
        self.bearer_token = self.get_token_from_server()
        self.headers = {"accept": "*/*", "Authorization": f"Bearer {self.bearer_token}"}

    def update_bearer_token(self) -> str:
        """
        Update the bearer token by fetching a new one from the server.

        Returns:
            str: The new bearer token

        Raises:
            requests.exceptions.RequestException: If the token request fails
        """
        self.bearer_token = self.get_token_from_server()
        self.headers["Authorization"] = f"Bearer {self.bearer_token}"
        return self.bearer_token

    def get_token_from_server(self) -> str:
        """
        Fetch a new authentication token from the server.

        Returns:
            str: The access token

        Raises:
            requests.exceptions.RequestException: If the token request fails
            ValueError: If the response doesn't contain an access token
        """
        url = self.config.base_url + self.config.endpoints["GET_TOKEN_ENDPOINT"]
        try:
            response = requests.post(
                url,
                json={
                    "username": self.config.credentials["username"],
                    "password": self.config.credentials["password"],
                },
                timeout=10,  # Add timeout to prevent hanging
            )
            response.raise_for_status()  # Raise exception for bad status codes
            token_data = response.json()

            if "accessToken" not in token_data:
                raise ValueError("Response does not contain access token")

            return token_data["accessToken"]

        except requests.exceptions.RequestException as e:
            raise requests.exceptions.RequestException(
                f"Failed to get token from server: {str(e)}"
            ) from e

    def get_detections(self):
        """
        Fetch detections data from the metadata service.

        Returns:
            dict: The JSON response containing detections data

        Raises:
            requests.exceptions.RequestException: If the detections request fails
        """
        url = self.config.base_url + self.config.endpoints["GET_DETECTIONS_ENDPOINT"]
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise requests.exceptions.RequestException(
                f"Failed to get detections from server: {str(e)}"
            ) from e

    def get_page_keys(self):
        """
        Fetch page keys data from the metadata service.

        Returns:
            dict: The JSON response containing page keys data

        Raises:
            requests.exceptions.RequestException: If the page keys request fails
        """
        url = self.config.base_url + self.config.endpoints["GET_PAGE_KEYS_ENDPOINT"]
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise requests.exceptions.RequestException(
                f"Failed to get page keys from server: {str(e)}"
            ) from e
        
    def get_detections_by_page_keys(self, page_key: str):
        """
        Fetch detections data from the metadata service by page keys.

        Args:
            page_key (str): The page key to fetch detections for

        Returns:
            dict: The JSON response containing detections data

        Raises:
            requests.exceptions.RequestException: If the detections request fails
        """
        url = self.config.base_url + self.config.endpoints["GET_DETECTIONS_BY_PAGE_KEYS_ENDPOINT"].format(page_key=page_key)
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise requests.exceptions.RequestException(
                f"Failed to get detections by page keys from server: {str(e)}"
            ) from e

    def get_camera_locations(self):
        """
        Fetch camera locations data from the metadata service.

        Returns:
            dict: The JSON response containing camera locations data

        Raises:
            requests.exceptions.RequestException: If the camera locations request fails
        """
        url = (
            self.config.base_url
            + self.config.endpoints["GET_CAMERA_LOCATIONS_ENDPOINT"]
        )
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise requests.exceptions.RequestException(
                f"Failed to get camera locations from server: {str(e)}"
            ) from e

    def get_video_sources(self):
        """
        Fetch video sources data from the metadata service.

        Returns:
            dict: The JSON response containing video sources data

        Raises:
            requests.exceptions.RequestException: If the video sources request fails
        """
        url = self.config.base_url + self.config.endpoints["GET_VIDEO_SOURCES_ENDPOINT"]
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise requests.exceptions.RequestException(
                f"Failed to get video sources from server: {str(e)}"
            ) from e
        
    def get_text_embedding(self, model_id: str, text: str):
        """
        Fetch text embedding from the metadata service.

        Args:
            model_id (str): The model ID to fetch text embedding for
            text (str): The text to fetch text embedding for
        """
        url = self.config.base_url + self.config.endpoints["GET_TEXT_EMBEDDING_ENDPOINT"].format(model_id=model_id)
        try:
            response = requests.post(url, headers=self.headers, json={"text": text})
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise requests.exceptions.RequestException(
                f"Failed to get text embedding from server: {str(e)}"
            ) from e
