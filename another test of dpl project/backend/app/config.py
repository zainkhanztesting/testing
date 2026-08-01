import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()

class Settings(BaseSettings):
    DB_SERVER: str = os.getenv("DB_SERVER", "database-1.crs4ywea05sq.eu-north-1.rds.amazonaws.com")
    DB_PORT: int = int(os.getenv("DB_PORT", "1433"))
    DB_NAME: str = os.getenv("DB_NAME", "master")
    DB_USER: str = os.getenv("DB_USER", "admin")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "zainchuttikr")
    DB_DRIVER: str = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    
    AGENTROUTER_API_KEY: str = os.getenv("AGENTROUTER_API_KEY", "sk-MxpahvsLXKvYGtvQwF37ede8dtLTccIDr0p3BZX76C3Xowzb")
    AGENTROUTER_BASE_URL: str = os.getenv("AGENTROUTER_BASE_URL", "https://agentrouter.org/v1")
    AGENT_MAX_LOOPS: int = 3

    @property
    def odbc_conn_str(self) -> str:
        return (
            f"DRIVER={{{self.DB_DRIVER}}};"
            f"SERVER={self.DB_SERVER},{self.DB_PORT};"
            f"DATABASE={self.DB_NAME};"
            f"UID={self.DB_USER};"
            f"PWD={self.DB_PASSWORD};"
            "Encrypt=no;"
            "TrustServerCertificate=yes;"
        )

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()