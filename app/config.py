class Config:
    JWT_ALGORITHM = "HS256"


class DevelopmentConfig(Config):
    DEBUG = True
    DATABASE = "dev.db"
    JWT_SECRET = "dev-secret-change-me-0123456789abcdef"  # temp


class TestingConfig(Config):
    DEBUG = False
    TESTING = True
    DATABASE = "test.db"
    JWT_SECRET = "test-secret-change-me-0123456789abcdef"  # temp


class ProductionConfig(Config):
    DEBUG = False
    DATABASE = "recipes.db"
    JWT_SECRET = "prod-secret-placeholder-0123456789abcdef"  # temp, replace with env var later