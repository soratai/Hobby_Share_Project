from typing import List

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = "FastAPI Project"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    API_PREFIX: str = "/api"

    # JWT 配置
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS 配置
    ALLOWED_ORIGINS: List[str] = ["*"]

    # PostgreSQL 分字段配置 —— 密码支持任意字符（@ # : / % 等），无需 URL 编码
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 5432
    DB_USER: str = "hobby"
    DB_PASSWORD: str = ""
    DB_NAME: str = "hobby_share"
    DB_DRIVER: str = "postgresql+psycopg"

    # Redis 配置：业务缓存与一次性登录验证码共用实例，通过 key 前缀隔离
    REDIS_HOST: str = "127.0.0.1"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: str = ""
    REDIS_KEY_PREFIX: str = "hobby_share"
    REDIS_SOCKET_TIMEOUT: float = 2.0
    CACHE_TTL_SECONDS: int = 300
    CAPTCHA_TTL_SECONDS: int = 300
    PASSWORD_FAIL_TTL_SECONDS: int = 600

    # 阿里云短信配置
    ALIYUN_SMS_ACCESS_KEY_ID: str = ""
    ALIYUN_SMS_ACCESS_KEY_SECRET: str = ""
    ALIYUN_SMS_SIGN_NAME: str = ""
    ALIYUN_SMS_TEMPLATE_CODE: str = ""
    ALIYUN_SMS_RESET_TEMPLATE_CODE: str = ""
    ALIYUN_SMS_BIND_TEMPLATE_CODE: str = ""
    ALIYUN_SMS_REGION_ID: str = "cn-hangzhou"
    SMS_CODE_TTL_SECONDS: int = 300
    SMS_CODE_LENGTH: int = 6
    SMS_SEND_INTERVAL_SECONDS: int = 60
    SMS_DAILY_LIMIT: int = 10

    # 微信小程序登录配置
    WECHAT_APP_ID: str = ""
    WECHAT_APP_SECRET: str = ""
    WECHAT_LOGIN_URL: str = "https://api.weixin.qq.com/sns/jscode2session"
    WECHAT_BIND_TICKET_TTL_SECONDS: int = 600

    # 阿里云 OSS（旅行图片直传）
    OSS_ENDPOINT: str = ""
    OSS_BUCKET: str = ""
    OSS_ACCESS_KEY_ID: str = ""
    OSS_ACCESS_KEY_SECRET: str = ""
    OSS_PUBLIC_BASE_URL: str = ""
    OSS_UPLOAD_DIR: str = "travel"
    OSS_MAX_SIZE_MB: int = 10
    OSS_POLICY_EXPIRE_SECONDS: int = 300

    # 只读便捷属性：通过 URL.create() 自动安全拼接密码（遇到特殊字符会自动做百分比编码）
    @computed_field
    @property
    def DATABASE_URL(self) -> str:  # noqa: N802
        from sqlalchemy.engine import URL

        return str(
            URL.create(
                self.DB_DRIVER,
                username=self.DB_USER,
                password=self.DB_PASSWORD,
                host=self.DB_HOST,
                port=self.DB_PORT,
                database=self.DB_NAME,
            )
        )

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",  # 容错：.env 里多写的字段不会让程序起不来
    )


settings = Settings()
