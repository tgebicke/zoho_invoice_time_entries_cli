# Zoho Time Entry Application

This application helps automate time entry submissions to Zoho Invoice using their API.

## Setup

1. Create a Conda environment:
```bash
conda create -n zoho-time python=3.11 -y
conda activate zoho-time
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure Zoho API credentials:
Create a `.env` file in the project root with the following variables:
```
ZOHO_CLIENT_ID=your_client_id
ZOHO_CLIENT_SECRET=your_client_secret
ZOHO_REFRESH_TOKEN=your_refresh_token
ZOHO_ORGANIZATION_ID=your_organization_id
```

## Usage

To use the time entry client:

```python
from src.zoho_client import ZohoClient
from datetime import datetime

client = ZohoClient()

# List available projects
projects = client.list_projects()

# Create a time entry
client.create_time_entry(
    project_id="your_project_id",
    task_id="your_task_id",
    date=datetime.now(),
    hours=2.5,
    description="Worked on feature X"
)

# List time entries for a specific month
time_entries = client.list_time_entries(
    year=2024,
    month=3,  # March
    project_id="optional_project_id"  # Optional: filter by project
)

# Print time entries
for entry in time_entries:
    print(f"Date: {entry['date']}, Hours: {entry['time']}, Description: {entry['description']}")
```

## Project Structure

- `src/` - Source code
- `config/` - Configuration files
- `tests/` - Test files
- `.env` - Environment variables
- `requirements.txt` - Python dependencies 