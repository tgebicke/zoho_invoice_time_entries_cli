# Zoho Time Entry CLI Application

A command-line interface for managing time entries in Zoho Invoice. This application allows you to easily enter time for weekdays throughout a month with an interactive CLI that supports zero-hour entries.

## Features

- **Interactive CLI**: Enter hours for each weekday in a month
- **Zero-hour support**: Properly handles 0-hour entries (no work days)
- **OAuth authentication**: Secure authentication with automatic refresh token management
- **Project integration**: Automatically creates and manages tasks
- **Month-based entry**: Split entries by first half and second half of the month
- **Review before submit**: Preview all entries before submitting to Zoho

## Setup

### 1. Clone the Repository
```bash
git clone git@github.com:tgebicke/zoho_invoice_time_entries_cli.git
cd zoho_invoice_time_entries_cli
```

### 2. Create a Python Environment
```bash
conda create -n zoho-time python=3.11 -y
conda activate zoho-time
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Zoho API Credentials
Create a `.env` file in the project root with the following variables:
```
ZOHO_CLIENT_ID=your_client_id
ZOHO_CLIENT_SECRET=your_client_secret
ZOHO_REFRESH_TOKEN=your_refresh_token
ZOHO_ORGANIZATION_ID=your_organization_id
```

**Note**: The application will automatically handle OAuth flow and refresh token management on first run if you don't have a refresh token.

## Usage

### Running the Application

From the project root directory:

```bash
python3 src/add_time_entries.py
```

### Interactive Workflow

1. **Authentication**: The app will automatically handle OAuth authentication if needed
2. **Project Selection**: View available projects in your Zoho account
3. **Month Selection**: Enter the month and year (format: MM/YYYY, e.g., 03/2024)
4. **Hour Entry**: For each weekday in the month:
   - Enter hours worked (default: 8)
   - Press Enter for default 8 hours
   - Enter `0` for zero hours (no work day)
   - Press Ctrl+C to skip remaining days
5. **Review**: View a table showing all entries split by first half and second half of the month
6. **Submit**: Confirm to submit entries to Zoho Invoice

### Example Session

```
$ python3 src/add_time_entries.py

Initializing Zoho client...
Using existing refresh token...

Fetching available projects...

Available projects:
- Assyst - CMS (ID: 5747860000000089213)

Enter the month for time entries:
Enter month (MM/YYYY): 03/2024

Enter hours for each weekday in March 2024
Press Enter for default value (8 hours)
To skip remaining days, press Ctrl+C

Hours for Friday, March 01 (default: 8): 8
Hours for Monday, March 04 (default: 8): 0
Hours for Tuesday, March 05 (default: 8): 6.5
...

First Half of Month (1st - 15th):
+------------------+--------+
| Date             | Hours  |
+==================+========+
| Friday, March 01 | 8.0    |
| Monday, March 04 | 0.0    |
| Tuesday, March 05| 6.5    |
+------------------+--------+
Total Hours: 14.5

Would you like to submit these time entries? (yes/no): yes

Submitting time entries for project: Assyst - CMS
Successfully created entry for Friday, March 01
Successfully created entry for Monday, March 04
Successfully created entry for Tuesday, March 05
...
Time entries submitted successfully!
```

## API Usage (Programmatic)

You can also use the ZohoClient directly in your own scripts:

```python
from src.zoho_client import ZohoClient
from datetime import date

client = ZohoClient()

# List available projects
projects = client.list_projects()

# Create a time entry
client.create_time_entry(
    project_id="your_project_id",
    task_id="your_task_id",
    date="2024-03-15",
    hours=8.0
)

# List time entries for a specific month
time_entries = client.list_time_entries(
    year=2024,
    month=3,  # March
    project_id="optional_project_id"
)
```

## Project Structure

```
├── src/
│   ├── add_time_entries.py    # Main CLI application
│   ├── zoho_client.py         # Zoho API client
│   ├── get_refresh_token.py   # OAuth token management
│   └── test_time_entries.py   # Testing utilities
├── config/
│   └── config.py              # Configuration management
├── .env                       # Environment variables (not in git)
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

## Key Features Explained

### Zero-Hour Entries
The application properly handles zero-hour entries by using Zoho's `log_time` parameter instead of begin/end times, ensuring accurate time tracking.

### Automatic Task Management
The app automatically creates a "Data Engineering" task if it doesn't exist, streamlining the time entry process.

### OAuth Flow
On first run, the application will:
1. Open your browser for Zoho authorization
2. Start a local server to receive the authorization code
3. Exchange the code for a refresh token
4. Save the refresh token for future use

## Troubleshooting

- **No projects found**: Ensure you have projects created in your Zoho Invoice account
- **Authentication errors**: Delete the `.env` file and run again to re-authenticate
- **API errors**: Check your Zoho organization ID and ensure your API credentials are correct

## Requirements

- Python 3.11+
- Zoho Invoice account with API access
- Internet connection for OAuth and API calls 