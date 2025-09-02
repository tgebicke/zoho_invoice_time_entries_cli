from pydantic import BaseModel
from dotenv import load_dotenv
import os

load_dotenv()

class ZohoConfig(BaseModel):
    """Configuration settings for Zoho API"""
    client_id: str = os.getenv('ZOHO_CLIENT_ID', '')
    client_secret: str = os.getenv('ZOHO_CLIENT_SECRET', '')
    refresh_token: str = os.getenv('ZOHO_REFRESH_TOKEN', '')
    organization_id: str = os.getenv('ZOHO_ORGANIZATION_ID', '')
    base_url: str = "https://www.zohoapis.com/invoice/v3"

config = ZohoConfig() 