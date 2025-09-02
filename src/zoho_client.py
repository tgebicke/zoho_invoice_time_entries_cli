import requests
from datetime import datetime
from typing import Optional, Dict, Any, List
from config.config import config
import calendar
import json
import http.server
import socketserver
import webbrowser
import os
from urllib.parse import parse_qs, urlparse

class ZohoAPIError(Exception):
    """Custom exception for Zoho API errors"""
    pass

class OAuthHandler(http.server.SimpleHTTPRequestHandler):
    auth_code = None  # Class variable to store the auth code

    def do_GET(self):
        """Handle the OAuth callback"""
        # Only handle the /accept/ path
        if not self.path.startswith('/accept/'):
            self.send_error(404, "Not Found")
            return
            
        parsed_url = urlparse(self.path)
        query_params = parse_qs(parsed_url.query)
        
        if 'code' in query_params:
            OAuthHandler.auth_code = query_params['code'][0]  # Store in class variable
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(b"Authorization successful! You can close this window.")
        else:
            self.send_error(400, "No authorization code received")

class ZohoClient:
    def __init__(self):
        self.config = config
        self.access_token = None
        self.token_expires_at = None
        self._ensure_credentials()

    def _ensure_credentials(self):
        """Ensure we have valid credentials, getting a refresh token if needed"""
        if not self.config.refresh_token:
            print("No refresh token found. Starting OAuth flow...")
            self._get_refresh_token()
        else:
            print("Using existing refresh token...")

    def _get_refresh_token(self):
        """Get a new refresh token through the OAuth flow"""
        # Try different ports if 8000 is in use
        ports = [8000, 8001, 8002, 8003, 8004]
        port = None
        
        for p in ports:
            try:
                # Test if port is available
                with socketserver.TCPServer(("", p), OAuthHandler) as httpd:
                    port = p
                    break
            except OSError:
                continue
                
        if port is None:
            raise ZohoAPIError("Could not find an available port for OAuth callback")
            
        print(f"Starting local server on port {port}...")
        
        # Clear any previous auth code
        OAuthHandler.auth_code = None
        
        # Open browser for authorization with correct scope and redirect URI
        redirect_uri = f"http://localhost:{port}/accept/"
        auth_url = f"https://accounts.zoho.com/oauth/v2/auth?response_type=code&client_id={self.config.client_id}&scope=ZohoInvoice.fullaccess.all&redirect_uri={redirect_uri}&access_type=offline&prompt=consent"
        print(f"\nOpening browser for authorization...")
        print(f"Authorization URL: {auth_url}")  # Print URL in case browser doesn't open
        webbrowser.open(auth_url)
        
        print("\nWaiting for authorization...")
        with socketserver.TCPServer(("", port), OAuthHandler) as httpd:
            httpd.handle_request()  # Handle one request and stop
            
            if not OAuthHandler.auth_code:
                raise ZohoAPIError("Failed to get authorization code")
            
            print("Received authorization code, exchanging for refresh token...")
            
            # Exchange code for refresh token
            token_url = "https://accounts.zoho.com/oauth/v2/token"
            data = {
                "code": OAuthHandler.auth_code,
                "client_id": self.config.client_id,
                "client_secret": self.config.client_secret,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code"
            }
            
            try:
                response = requests.post(token_url, data=data)
                response.raise_for_status()
                token_data = response.json()
                
                if 'refresh_token' not in token_data:
                    print("Error response:", json.dumps(token_data, indent=2))
                    raise ZohoAPIError("No refresh token in response")
                
                # Update the .env file with the new refresh token
                self._update_env_file(token_data['refresh_token'])
                self.config.refresh_token = token_data['refresh_token']
                print("Successfully obtained and saved refresh token")
                
            except Exception as e:
                print(f"Error exchanging code for refresh token: {str(e)}")
                raise ZohoAPIError(f"Failed to get refresh token: {str(e)}")

    def _update_env_file(self, refresh_token):
        """Update the .env file with the new refresh token"""
        env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
        
        # Read existing .env file
        with open(env_path, 'r') as f:
            lines = f.readlines()
        
        # Update or add refresh token
        refresh_token_line = f"ZOHO_REFRESH_TOKEN={refresh_token}\n"
        found = False
        
        for i, line in enumerate(lines):
            if line.startswith('ZOHO_REFRESH_TOKEN='):
                lines[i] = refresh_token_line
                found = True
                break
        
        if not found:
            lines.append(refresh_token_line)
        
        # Write back to .env file
        with open(env_path, 'w') as f:
            f.writelines(lines)

    def _get_access_token(self) -> str:
        """Get a new access token using the refresh token"""
        url = "https://accounts.zoho.com/oauth/v2/token"
        params = {
            "refresh_token": self.config.refresh_token,
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "grant_type": "refresh_token"
        }
        
        try:
            print("Requesting new access token...")
            response = requests.post(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            if 'access_token' not in data:
                print("Error response from Zoho:", json.dumps(data, indent=2))
                raise ZohoAPIError("No access token in response")
                
            print("Successfully obtained new access token")
            self.access_token = data["access_token"]
            return self.access_token
            
        except requests.exceptions.RequestException as e:
            print(f"Error during token request: {str(e)}")
            if hasattr(e.response, 'text'):
                print("Response content:", e.response.text)
            raise ZohoAPIError(f"Failed to get access token: {str(e)}")

    def _ensure_token(self) -> str:
        """Ensure we have a valid access token"""
        if not self.access_token:
            return self._get_access_token()
        return self.access_token

    def _make_request(self, method: str, endpoint: str, **kwargs) -> dict:
        """Make a request to the Zoho API with proper authentication."""
        token = self._ensure_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "X-com-zoho-invoice-organizationid": self.config.organization_id
        }
        
        if 'json' in kwargs:
            headers["Content-Type"] = "application/json"
            
        if 'headers' in kwargs:
            headers.update(kwargs['headers'])
            kwargs.pop('headers')
            
        try:
            response = requests.request(
                method,
                endpoint,
                headers=headers,
                **kwargs
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error making request: {str(e)}")
            if hasattr(e.response, 'text'):
                print("Response content:", e.response.text)
            raise ZohoAPIError(f"Failed to make request: {str(e)}")

    def list_time_entries(self, year: int, month: int, project_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List time entries for a specific month and year.
        
        Args:
            year: The year to fetch entries for
            month: The month to fetch entries for (1-12)
            project_id: Optional project ID to filter entries
        
        Returns:
            List of time entries for the specified month
        """
        if not project_id:
            raise ZohoAPIError("Project ID is required to fetch time entries")
            
        # Calculate start and end dates for the month
        _, last_day = calendar.monthrange(year, month)
        start_date = f"{year}-{month:02d}-01"
        end_date = f"{year}-{month:02d}-{last_day}"
        
        params = {
            "date_start": start_date,
            "date_end": end_date
        }
            
        try:
            print(f"Fetching time entries from {start_date} to {end_date}...")
            data = self._make_request(
                "GET",
                f"{self.config.base_url}/projects/{project_id}/timeentries",
                params=params
            )
            
            if 'time_entries' not in data:
                print("API Response:", json.dumps(data, indent=2))
                return []
                
            return data.get("time_entries", [])
            
        except ZohoAPIError as e:
            print(f"Error fetching time entries: {str(e)}")
            raise

    def create_time_entry(self, project_id: str, task_id: str, date: str, hours: float) -> dict:
        """Create a time entry for a specific project and task."""
        endpoint = f"{self.config.base_url}/projects/timeentries"
        
        # Format date as YYYY-MM-DD
        formatted_date = datetime.strptime(date, "%Y-%m-%d").strftime("%Y-%m-%d")
        
        # Format hours as HH:mm format
        hours_int = int(hours)
        minutes_int = int((hours - hours_int) * 60)
        log_time = f"{hours_int:02d}:{minutes_int:02d}"
        
        data = {
            "project_id": project_id,
            "task_id": task_id,
            "log_date": formatted_date,
            "log_time": log_time,  # Use log_time in HH:mm format instead of time_spent with begin/end times
            "is_billable": True,
            "notes": "Regular work day"
        }
        
        print(f"Request data: {json.dumps(data, indent=2)}")
        
        response = self._make_request("POST", endpoint, json=data)
        print(f"Response: {json.dumps(response, indent=2)}")
        return response

    def list_projects(self) -> Dict[str, Any]:
        """Get list of available projects"""
        try:
            return self._make_request("GET", f"{self.config.base_url}/projects")
        except ZohoAPIError as e:
            print(f"Error listing projects: {str(e)}")
            raise

    def list_tasks(self, project_id: str) -> Dict[str, Any]:
        """
        List tasks for a specific project.
        
        Args:
            project_id: The project ID to fetch tasks for
        
        Returns:
            Dictionary containing the list of tasks
        """
        try:
            data = self._make_request("GET", f"{self.config.base_url}/projects/{project_id}/tasks")
            
            # If the response has a 'task' key with a list, wrap it in tasks
            if 'task' in data and isinstance(data['task'], list):
                return {'tasks': data['task']}
            
            # If no tasks found, return empty list
            return {'tasks': []}
            
        except ZohoAPIError as e:
            print(f"Error fetching tasks: {str(e)}")
            raise

    def create_task(self, project_id: str, task_name: str, description: str = "") -> Dict[str, Any]:
        """
        Create a new task in a project.
        
        Args:
            project_id: The project ID to create the task in
            task_name: Name of the task
            description: Optional description of the task
        
        Returns:
            Dictionary containing the created task details
        """
        data = {
            "task_name": task_name,
            "description": description
        }
        
        try:
            return self._make_request(
                "POST",
                f"{self.config.base_url}/projects/{project_id}/tasks",
                json=data
            )
        except ZohoAPIError as e:
            print(f"Error creating task: {str(e)}")
            raise 