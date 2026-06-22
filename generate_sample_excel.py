import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

sample_data = [
    {
        "ticket_id": "JIRA-101",
        "summary": "Login page error",
        "description": "Users receive a 500 error when logging in after password reset.",
        "status": "Open",
        "assignee": "alice",
        "linked_ticket_ids": "JIRA-102",
    },
    {
        "ticket_id": "JIRA-102",
        "summary": "Authentication service timeout",
        "description": "OAuth provider takes longer than 3 seconds and causes downstream failures.",
        "status": "In Progress",
        "assignee": "bob",
        "linked_ticket_ids": "JIRA-103",
    },
    {
        "ticket_id": "JIRA-103",
        "summary": "Database connection instability",
        "description": "Intermittent connectivity issues from app servers to the database.",
        "status": "Resolved",
        "assignee": "carol",
        "linked_ticket_ids": "",
    },
]

df = pd.DataFrame(sample_data)
output_file = DATA_DIR / "sample_tickets.xlsx"
df.to_excel(output_file, index=False)
print(f"Sample Excel generated at: {output_file}")
