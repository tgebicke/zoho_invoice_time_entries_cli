import sys
import os
from datetime import datetime, date
import calendar
from tabulate import tabulate
from typing import Dict, List, Tuple

# Add the project root directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.zoho_client import ZohoClient, ZohoAPIError

def get_month_input() -> Tuple[int, int]:
    """Get year and month from user input."""
    while True:
        try:
            month_str = input("Enter month (MM/YYYY): ")
            month, year = map(int, month_str.split('/'))
            if 1 <= month <= 12 and year >= 2000:
                return month, year
            print("Invalid month/year. Please enter a valid month (1-12) and year (2000 or later).")
        except ValueError:
            print("Invalid format. Please use MM/YYYY format (e.g., 03/2024).")

def get_hours_input(day: date) -> float:
    """Get hours input for a specific day."""
    try:
        hours_str = input(f"Hours for {day.strftime('%A, %B %d')} (default: 8): ").strip()
        if not hours_str:
            return 8.0
        hours = float(hours_str)
        if 0 <= hours <= 24:
            return hours
        else:
            print("Hours must be between 0 and 24.")
            return 8.0  # Default to 8 if invalid input
    except ValueError:
        print("Invalid input. Using default value of 8 hours.")
        return 8.0

def get_weekday_hours(year: int, month: int) -> List[Tuple[date, float]]:
    """Get hours for each weekday in the month."""
    entries = []
    cal = calendar.monthcalendar(year, month)
    
    for week in cal:
        for day in week:
            if day != 0:  # Skip weekends
                current_date = date(year, month, day)
                if current_date.weekday() < 5:  # Monday = 0, Friday = 4
                    hours = get_hours_input(current_date)
                    entries.append((current_date, hours))
    
    return entries

def split_entries_by_half_month(entries: List[Tuple[date, float]]) -> Tuple[List[Tuple[date, float]], List[Tuple[date, float]]]:
    """Split entries into first half and second half of the month."""
    first_half = []
    second_half = []
    
    for entry_date, hours in entries:
        if entry_date.day <= 15:
            first_half.append((entry_date, hours))
        else:
            second_half.append((entry_date, hours))
    
    return first_half, second_half

def display_entries_table(first_half: List[Tuple[date, float]], second_half: List[Tuple[date, float]]):
    """Display entries in a table format with totals."""
    # Prepare data for first half
    first_half_data = []
    first_half_total = 0
    for entry_date, hours in first_half:
        first_half_data.append([
            entry_date.strftime('%A, %B %d'),
            f"{hours:.1f}"
        ])
        first_half_total += hours
    
    # Prepare data for second half
    second_half_data = []
    second_half_total = 0
    for entry_date, hours in second_half:
        second_half_data.append([
            entry_date.strftime('%A, %B %d'),
            f"{hours:.1f}"
        ])
        second_half_total += hours
    
    # Display tables
    print("\nFirst Half of Month (1st - 15th):")
    print(tabulate(first_half_data, headers=['Date', 'Hours'], tablefmt='grid'))
    print(f"Total Hours: {first_half_total:.1f}")
    
    print("\nSecond Half of Month (16th - End):")
    print(tabulate(second_half_data, headers=['Date', 'Hours'], tablefmt='grid'))
    print(f"Total Hours: {second_half_total:.1f}")
    
    print(f"\nTotal Hours for Month: {first_half_total + second_half_total:.1f}")

def get_task_id(client: ZohoClient, project_id: str) -> str:
    """Get the task ID for Data Engineering, creating it if it doesn't exist."""
    try:
        tasks = client.list_tasks(project_id)
        if not tasks or 'tasks' not in tasks:
            print("No tasks found. Creating Data Engineering task...")
            task = client.create_task(
                project_id=project_id,
                task_name="Data Engineering",
                description="Regular data engineering work"
            )
            return task['task']['task_id']
            
        for task in tasks['tasks']:
            if isinstance(task, dict) and task.get('task_name') == 'Data Engineering':
                return task['task_id']
                
        print("Data Engineering task not found. Creating it...")
        task = client.create_task(
            project_id=project_id,
            task_name="Data Engineering",
            description="Regular data engineering work"
        )
        return task['task']['task_id']
    except Exception as e:
        print(f"Error managing tasks: {str(e)}")
        raise

def submit_entries(client: ZohoClient, entries: List[Tuple[date, float]], project_id: str):
    """Submit time entries to Zoho."""
    # Get the task ID for Data Engineering
    task_id = get_task_id(client, project_id)
    print(f"Using task ID: {task_id} for Data Engineering")
    
    for entry_date, hours in entries:
        try:
            client.create_time_entry(
                project_id=project_id,
                task_id=task_id,
                date=entry_date.strftime("%Y-%m-%d"),
                hours=hours
            )
            print(f"Successfully created entry for {entry_date.strftime('%A, %B %d')}")
        except Exception as e:
            print(f"Error creating entry for {entry_date.strftime('%A, %B %d')}: {str(e)}")

def main():
    try:
        # Initialize the client
        print("Initializing Zoho client...")
        client = ZohoClient()
        
        # Get project list
        print("\nFetching available projects...")
        projects = client.list_projects()
        
        if not projects or 'projects' not in projects or not projects['projects']:
            print("No projects found. Please create a project in Zoho first.")
            return
            
        print("\nAvailable projects:")
        for project in projects['projects']:
            print(f"- {project.get('project_name')} (ID: {project.get('project_id')})")
        
        # Get month input
        print("\nEnter the month for time entries:")
        month, year = get_month_input()
        
        # Get hours for each weekday
        print(f"\nEnter hours for each weekday in {calendar.month_name[month]} {year}")
        print("Press Enter for default value (8 hours)")
        print("To skip remaining days, press Ctrl+C")
        
        entries = []  # Initialize entries list
        try:
            entries = get_weekday_hours(year, month)
        except KeyboardInterrupt:
            print("\nSkipping remaining days...")
            if not entries:
                print("No entries to process.")
                return
        
        # Split entries by half month
        first_half, second_half = split_entries_by_half_month(entries)
        
        # Display entries for review
        display_entries_table(first_half, second_half)
        
        # Confirm submission
        while True:
            response = input("\nWould you like to submit these time entries? (yes/no): ").lower()
            if response in ['yes', 'no']:
                break
            print("Please enter 'yes' or 'no'.")
        
        if response == 'yes':
            print("\nSubmitting time entries for project: Assyst - CMS")
            
            # Submit entries
            submit_entries(client, entries, "5747860000000089213")
            print("\nTime entries submitted successfully!")
        else:
            print("\nTime entries not submitted.")
            
    except Exception as e:
        print(f"Error occurred: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 