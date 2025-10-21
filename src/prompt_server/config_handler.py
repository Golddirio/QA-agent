import yaml
from pathlib import Path
from typing import Dict, Any


class ConfigHandler:
    """
    Handler for metadata service configuration.
    Loads and provides access to configuration parameters from YAML file.
    """

    def __init__(self, config_path: str = "config_api.yaml"):
        self.config_path = Path(config_path).resolve()
        self._config: Dict[str, Any] = {}
        self.load_config()

    def load_config(self) -> None:
        """Load configuration from YAML file."""
        try:
            with open(self.config_path, "r") as file:
                self._config = yaml.safe_load(file)
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Configuration file not found at {self.config_path}"
            )
        except yaml.YAMLError as e:
            raise ValueError(f"Error parsing YAML configuration: {e}")

    @property
    def base_url(self) -> str:
        """Get the base URL for the metadata service."""
        return self._config["metadata_service"]["base_url"]

    @property
    def endpoints(self) -> Dict[str, str]:
        """Get all API endpoints."""
        return self._config["metadata_service"]["endpoints"]

    @property
    def timeout(self) -> int:
        """Get request timeout setting."""
        return self._config["metadata_service"]["timeout"]

    @property
    def retry_attempts(self) -> int:
        """Get number of retry attempts."""
        return self._config["metadata_service"]["retry_attempts"]

    @property
    def credentials(self) -> Dict[str, str]:
        """Get user credentials."""
        return {
            "username": self._config["credentials"]["username"],
            "password": self._config["credentials"]["password"],
        }

    def get_endpoint(self, endpoint_name: str) -> str:
        """
        Get a specific endpoint URL by combining base URL and endpoint path.

        Args:
            endpoint_name: The name of the endpoint to get

        Returns:
            Complete URL for the endpoint

        Raises:
            KeyError: If the endpoint name doesn't exist in configuration
        """
        if endpoint_name not in self.endpoints:
            raise KeyError(f"Endpoint '{endpoint_name}' not found in configuration")
        return f"{self.base_url}{self.endpoints[endpoint_name]}"

    def get_full_endpoint_url(self, endpoint_key: str) -> str:
        """
        Get the full URL for a specific endpoint.

        Args:
            endpoint_key: The key of the endpoint (e.g., 'GET_TOKEN_ENDPOINT')

        Returns:
            str: The complete URL including base URL and endpoint path
        """
        return f"{self.base_url}{self.endpoints[endpoint_key]}"