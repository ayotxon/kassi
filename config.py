import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    WHATSAPP_TOKEN: str = os.getenv("WHATSAPP_TOKEN", "")
    PHONE_NUMBER_ID: str = os.getenv("PHONE_NUMBER_ID", "")
    VERIFY_TOKEN: str = os.getenv("VERIFY_TOKEN", "kassi_verify_token_2024")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./kassi.db")
    SAVINGS_RATE: float = float(os.getenv("SAVINGS_RATE", "0.05"))
    SAVINGS_THRESHOLD: float = float(os.getenv("SAVINGS_THRESHOLD", "5000"))
    DAILY_SUMMARY_HOUR: int = int(os.getenv("DAILY_SUMMARY_HOUR", "20"))
    TIMEZONE: str = os.getenv("TIMEZONE", "Africa/Abidjan")
    BASE_URL: str = os.getenv("BASE_URL", "http://localhost:8000")


config = Config()
