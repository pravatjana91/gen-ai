# Neo4j + Jira RAG Application

This repository contains a Retrieval-Augmented Generation (RAG) demo app that:
- loads Jira ticket data from an Excel file or directly from a live Jira instance,
- stores tickets and linked ticket relationships into Neo4j,
- retrieves related ticket context,
- generates answers using Claude.

## Files
- `app.py` - Streamlit user interface.
- `neo4j_loader.py` - Excel/Jira ingestion and graph retrieval helpers.
- `rag_client.py` - Prompt creation and Claude completion helper.
- `generate_sample_excel.py` - Generates a sample Excel file for testing.
- `requirements.txt` - Python dependencies.
- `.env.example` - Environment variable template.

## Setup
1. Install Python dependencies:

```powershell
python -m pip install -r requirements.txt
```

2. Create `data/sample_tickets.xlsx` or use `generate_sample_excel.py`:

```powershell
python generate_sample_excel.py
```

3. Set environment variables by copying `.env.example` to `.env` and updating values.

Example `.env`:

```text
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password
CLAUDE_API_KEY=your_claude_api_key

# Jira Settings
JIRA_URL=https://your-domain.atlassian.net
JIRA_USER=your-email@example.com
JIRA_API_TOKEN=your_jira_api_token
```

4. Run the app:

```powershell
streamlit run app.py
```

## Excel schema
The Excel file should include these columns:
- `ticket_id` (required)
- `summary`
- `description`
- `status`
- `assignee`
- `linked_ticket_ids` (comma-separated IDs)

## Usage
1. Ingest Jira tickets into Neo4j:
   - **Excel Upload Tab**: Upload your Excel file in the Streamlit UI and click "Ingest Excel into Neo4j".
   - **Live Jira Import Tab**: Provide your Jira URL, Email/Username, and API Token in the sidebar settings. Then input a JQL query and click "Import from Jira and Ingest".
2. Ask a question or search by ticket ID.
3. View retrieved linked tickets and generated answer.

## Notes
- Ticket relationships are stored as `(:Ticket)-[:LINKS_TO]->(:Ticket)`.
- If `CLAUDE_API_KEY` is not set, the app still shows retrieved ticket context.

