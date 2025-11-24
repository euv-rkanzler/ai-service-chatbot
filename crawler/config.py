from pydantic_settings import BaseSettings, SettingsConfigDict

class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    app_title: str = "Viadrina Library Assistant - Crawler"
    database_url: str = "sqlite:///./chatbot.db"
    log_file: str = "crawler.log"

settings = AppSettings()