from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    namespace: str = "self-healing"
    watch_interval_seconds: int = 15
    backend_url: str = "http://backend:8000"
    cluster_name: str = "kind-self-healing"
    webhook_url: str = ""
    notify_email: str = ""
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
