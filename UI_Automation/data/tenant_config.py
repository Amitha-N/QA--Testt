"""
Multi-Tenant Configuration for Recruiterflow
Manage multiple staging and production environments
"""

from dataclasses import dataclass
from typing import List, Optional
import os

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

@dataclass
class TenantConfig:
    """Configuration for a single tenant/environment"""
    id: str
    name: str
    base_url: str
    api_key: Optional[str] = None
    enabled: bool = True
    environment: str = "staging"  # staging or production
    
class TenantManager:
    """Manage multiple tenant configurations"""
    
    # Load account-level API key from environment (same for all tenants)
    ACCOUNT_API_KEY = os.getenv('API_KEY', '')
    
    TENANTS = {
        "eu03": TenantConfig(
            id="eu03",
            name="EU03 Staging",
            base_url="https://rfstaging.xyz/login",
            api_key=ACCOUNT_API_KEY,  # Shared API key
            environment="staging",
            enabled=True
        ),
        "eu04": TenantConfig(
            id="eu04",
            name="EU04 Staging",
            base_url="https://recruiterflowmail.com/login",
            api_key=ACCOUNT_API_KEY,  # Shared API key
            environment="staging",
            enabled=True
        ),
        "eu05": TenantConfig(
            id="eu05",
            name="EU05 Staging",
            base_url="https://recruiterflow.co/login",
            environment="staging",
            enabled=True
        ),
        "eu06": TenantConfig(
            id="eu06",
            name="EU06 Staging",
            base_url="https://recruiterflow.net/login",
            environment="staging",
            enabled=True
        ),
        "eu07": TenantConfig(
            id="eu07",
            name="EU07 Staging",
            base_url="https://therecruiterflow.com/login",
            environment="staging",
            enabled=True
        ),
        "eu08": TenantConfig(
            id="eu08",
            name="EU08 Staging",
            base_url="https://recruiter-flow.com/login",
            environment="staging",
            enabled=True
        ),
        "eu09": TenantConfig(
            id="eu09",
            name="EU09 Staging",
            base_url="https://recruitersflowhq.com/login",
            environment="staging",
            enabled=True
        ),
        "eu10": TenantConfig(
            id="eu10",
            name="EU10 Staging",
            base_url="https://recruiterflow.co.uk/login",
            environment="staging",
            enabled=True
        ),
        "eu11": TenantConfig(
            id="eu11",
            name="EU11 Staging",
            base_url="https://sourcingcandidates.com/login",
            environment="staging",
            enabled=True
        ),
        "eu12": TenantConfig(
            id="eu12",
            name="EU12 Staging",
            base_url="https://trackcandidates.com/login",
            environment="staging",
            enabled=True
        ),
        "eu13": TenantConfig(
            id="eu13",
            name="EU13 Staging",
            base_url="https://engagecandidates.com/login",
            environment="staging",
            enabled=True
        ),
        "eu14": TenantConfig(
            id="eu14",
            name="EU14 Staging",
            base_url="https://recruitproactively.com/login",
            environment="staging",
            enabled=True
        ),
        "eu15": TenantConfig(
            id="eu15",
            name="EU15 Staging",
            base_url="https://recruiterflow.org/login",
            environment="staging",
            enabled=True
        ),
        "prod": TenantConfig(
            id="prod",
            name="Production",
            base_url="https://recruiterflow.com/",
            api_key=ACCOUNT_API_KEY,  # Shared API key
            environment="production",
            enabled=True
        ),
    }
    
    @classmethod
    def get_tenant(cls, tenant_id: str) -> Optional[TenantConfig]:
        """Get a specific tenant configuration"""
        return cls.TENANTS.get(tenant_id)
    
    @classmethod
    def get_enabled_tenants(cls) -> List[TenantConfig]:
        """Get all enabled tenants"""
        return [t for t in cls.TENANTS.values() if t.enabled]
    
    @classmethod
    def list_tenants(cls):
        """Print all available tenants and their status"""
        print("\n" + "="*90)
        print("Available Tenants for Testing")
        print("="*90)
        print(f"{'ID':<10} {'Environment':<12} {'Status':<12} {'URL':<50}")
        print("-"*90)
        for tenant_id, config in sorted(cls.TENANTS.items()):
            status = "✅ ENABLED" if config.enabled else "❌ DISABLED"
            print(f"{tenant_id:<10} {config.environment:<12} {status:<12} {config.base_url:<50}")
        print("="*90)
        
        # Display API key status
        if cls.ACCOUNT_API_KEY:
            print(f"\n✅ Account API key loaded: {cls.ACCOUNT_API_KEY[:10]}...")
        else:
            print("\n⚠️  No API key found. Set API_KEY in .env file")