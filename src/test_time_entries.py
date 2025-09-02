import sys
import os

# Add the project root directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.zoho_client import ZohoClient
from datetime import datetime

def main():
    try:
        # Initialize the client (it will handle OAuth automatically if needed)
        print("Initializing Zoho client...")
        client = ZohoClient()
        
        # List available projects
        print("\nFetching available projects...")
        projects = client.list_projects()
        
        if not projects or 'projects' not in projects:
            print("No projects found or invalid response")
            print("Response:", projects)
            return
            
        print(f"\nFound {len(projects['projects'])} projects:")
        print("-" * 80)
        
        for project in projects['projects']:
            print(f"Project Name: {project.get('project_name')}")
            print(f"Project ID: {project.get('project_id')}")
            print(f"Status: {project.get('status')}")
            print(f"Description: {project.get('description', 'No description available')}")
            print(f"Customer Name: {project.get('customer_name', 'No customer assigned')}")
            print(f"Created Date: {project.get('created_date')}")
            print("-" * 80)

    except Exception as e:
        print(f"Error occurred: {str(e)}")

if __name__ == "__main__":
    main() 