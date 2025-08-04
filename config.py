# Court Data Fetcher - Configuration
# Environment-specific settings for different deployment scenarios

import os
from datetime import timedelta

class Config:
    """Base configuration class"""
    
    # Flask Settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # Database Settings
    DATABASE_URL = os.environ.get('DATABASE_URL') or 'sqlite:///court_data.db'
    
    # Application Settings
    COURT_BASE_URL = 'https://delhihighcourt.nic.in'
    CASE_SEARCH_URL = 'https://delhihighcourt.nic.in/web/case-history-0'
    
    # File Upload Settings
    UPLOAD_FOLDER = 'downloads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    
    # Browser Settings
    BROWSER_HEADLESS = True
    BROWSER_TIMEOUT = 30000  # 30 seconds
    
    # Rate Limiting
    RATELIMIT_STORAGE_URL = "memory://"
    RATELIMIT_DEFAULT = "100 per hour"
    
    # Logging
    LOG_LEVEL = os.environ.get('LOG_LEVEL') or 'INFO'
    LOG_FILE = 'logs/app.log'
    
    # Security
    SESSION_COOKIE_SECURE = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    FLASK_ENV = 'development'
    
    # Browser Settings for Development
    BROWSER_HEADLESS = False  # Show browser in development
    
    # Less strict rate limiting for development
    RATELIMIT_DEFAULT = "1000 per hour"
    
    # Development database
    DATABASE_URL = 'sqlite:///court_data_dev.db'

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    FLASK_ENV = 'production'
    
    # Security settings for production
    SESSION_COOKIE_SECURE = True
    
    # Strict rate limiting for production
    RATELIMIT_DEFAULT = "50 per hour"
    
    # Production database
    DATABASE_URL = os.environ.get('DATABASE_URL') or 'sqlite:///court_data_prod.db'
    
    # Enhanced browser settings for production
    BROWSER_ARGS = [
        '--no-sandbox',
        '--disable-dev-shm-usage',
        '--disable-blink-features=AutomationControlled',
        '--disable-web-security'
    ]

class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    DEBUG = True
    
    # Use in-memory database for testing
    DATABASE_URL = 'sqlite:///:memory:'
    
    # Disable rate limiting for tests
    RATELIMIT_ENABLED = False
    
    # Mock browser for testing
    BROWSER_HEADLESS = True
    USE_MOCK_DATA = True

class DockerConfig(Config):
    """Docker container configuration"""
    DEBUG = False
    
    # Docker-specific settings
    HOST = '0.0.0.0'
    PORT = int(os.environ.get('PORT', 5000))
    
    # Database in container
    DATABASE_URL = os.environ.get('DATABASE_URL') or 'sqlite:///app/court_data.db'
    
    # Container-optimized browser settings
    BROWSER_ARGS = [
        '--no-sandbox',
        '--disable-dev-shm-usage',
        '--disable-gpu',
        '--disable-extensions',
        '--disable-setuid-sandbox'
    ]

# Configuration mapping
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'docker': DockerConfig,
    'default': DevelopmentConfig
}

def get_config():
    """Get configuration based on environment"""
    return config.get(os.environ.get('FLASK_ENV', 'default'), DevelopmentConfig)
