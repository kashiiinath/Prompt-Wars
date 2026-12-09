from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Google Gemini & ADK
    google_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    # Server
    host: str = "0.0.0.0"
    port: int = 8080
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Autonomous Engine Limits
    max_execution_iterations: int = 25
    max_agent_retries: int = 2
    agent_timeout_seconds: int = 90
    rate_limit_requests_per_minute: int = 60

    # Firebase / Google Cloud
    firebase_project_id: str = ""
    firebase_service_account_json: str = ""
    google_application_credentials: str = ""
    allow_dev_auth: bool = True
    enable_cloud_logging: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_gemini_configured(self) -> bool:
        return bool(self.google_api_key and self.google_api_key != "your_gemini_api_key_here")

    @property
    def is_firebase_configured(self) -> bool:
        return bool(
            self.firebase_service_account_json
            or self.google_application_credentials
            or self.firebase_project_id
        )


settings = Settings()

