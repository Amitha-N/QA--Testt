
import os
import uuid
from typing import Dict, List
import logging
import faker
import re
import random

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ Loaded environment variables from .env file")
except ImportError:
    print("ℹ️  python-dotenv not installed, loading from system environment variables only")
except Exception as e:
    print(f"⚠️  Could not load .env file: {e}")
    print("ℹ️  Falling back to system environment variables")

# Configure logging for credentials management
logger = logging.getLogger(__name__)

class CredentialsManager:
    """Secure credentials management using environment variables"""
    
    @staticmethod
    def get_test_credentials() -> List[Dict[str, str]]:
        """
        Get test credentials from environment variables.
        
        Returns:
            List of credential dictionaries
            
        Raises:
            ValueError: If required environment variables are missing
        """
        required_vars = ['TEST_EMAIL', 'TEST_PASSWORD']
        missing_vars = [var for var in required_vars if not os.getenv(var)]
        
        if missing_vars:
            logger.error(f"Missing required environment variables: {missing_vars}")
            raise ValueError(
                f"Missing environment variables: {missing_vars}. "
                f"Please set them in your .env file or environment."
            )
        
        return [
            {
                'email': os.getenv('TEST_EMAIL'),
                'password': os.getenv('TEST_PASSWORD'),
                'loginType': os.getenv('TEST_LOGIN_TYPE', 'Google cred')
            }
        ]
    
    @staticmethod
    def get_base_url() -> str:
        """
        Get base URL from environment variables.
        
        Returns:
            Base URL for testing
        """
        env = os.getenv('TEST_ENVIRONMENT', 'prod').lower()
        url_mapping = {
            'dev': 'https://dev.recruiterflow.com/',
            'staging': 'https://staging.recruiterflow.com/',
            'prod': 'https://www.recruiterflow.com/'
        }

        
        return os.getenv('TEST_BASE_URL', url_mapping.get(env, url_mapping['prod']))

# Backward compatibility - but now secure
try:
    test_credentials = CredentialsManager.get_test_credentials()
    base_url = CredentialsManager.get_base_url()
    logger.info(f"Loaded credentials for environment: {os.getenv('TEST_ENVIRONMENT', 'default')}")
except ValueError as e:
    logger.warning(f"Could not load credentials from environment: {e}")
    logger.warning("Using fallback configuration - ensure environment variables are set for security")
    
    # Fallback for development only - remove in production
    test_credentials = [
        {
            'email': 'PLEASE_SET_TEST_EMAIL_ENV_VAR',
            'password': 'PLEASE_SET_TEST_PASSWORD_ENV_VAR',
            'loginType': 'Google cred'
        }
    ]
    base_url = "https://recruiterflow.com/"


class FakerData:
    """Faker data for test data"""
    def __init__(self):
        self.faker = faker.Faker()

    def get_first_name(self):
        return self.faker.first_name()

    def get_last_name(self):
        return self.faker.last_name()

    def get_unique_first_name(self) -> str:
        """Faker first name with a short unique suffix (parallel runs / duplicate checks)."""
        return f"{self.get_first_name()}_{uuid.uuid4().hex[:8]}"

    def get_unique_last_name(self) -> str:
        """Faker last name with a short unique suffix."""
        return f"{self.get_last_name()}_{uuid.uuid4().hex[:8]}"

    def get_email(self):
        return self.faker.email()

    def get_phone_number(self):
        """Generate a clean phone number with only digits (10 digits)"""
        # Generate a phone number and strip all non-digit characters
        phone = self.faker.phone_number()
        clean_phone = re.sub(r'\D', '', phone)  # Remove all non-digit characters
        
        # Ensure it's exactly 10 digits (common format)
        if len(clean_phone) < 10:
            # Pad with random digits if too short
            clean_phone += ''.join([str(random.randint(0, 9)) for _ in range(10 - len(clean_phone))])
        elif len(clean_phone) > 10:
            # Trim if too long
            clean_phone = clean_phone[:10]
        
        return clean_phone

    def get_job_name(self):
        """Generate a clean job name with only alphabets and spaces (no apostrophes or special chars)"""
        job_name = self.faker.job()
        # Remove apostrophes and keep only letters, spaces, and hyphens
        clean_job_name = re.sub(r"[^a-zA-Z\s-]", "", job_name)
        # Remove extra spaces
        clean_job_name = re.sub(r'\s+', ' ', clean_job_name).strip()
        return clean_job_name

    def get_company_name(self):
        """Generate a clean company name with only alphabets, spaces, and hyphens"""
        company_name = self.faker.company()
        # Remove apostrophes and special chars, keep only letters, spaces, and hyphens
        clean_company_name = re.sub(r"[^a-zA-Z\s-]", "", company_name)
        # Remove extra spaces
        clean_company_name = re.sub(r'\s+', ' ', clean_company_name).strip()
        return clean_company_name

    def get_location(self):
        """Generate a clean location name with only alphabets, spaces, and hyphens"""
        location = self.faker.city()
        # Remove apostrophes and special chars, keep only letters, spaces, and hyphens
        clean_location = re.sub(r"[^a-zA-Z\s-]", "", location)
        # Remove extra spaces
        clean_location = re.sub(r'\s+', ' ', clean_location).strip()
        return clean_location
   

   