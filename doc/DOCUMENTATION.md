# Neo4j + Jira RAG Application Documentation

This document provides a comprehensive guide to the architecture, database schema, ingestion layers, RAG flow, and setup instructions for the Neo4j + Jira RAG application.

---

## 1. Project Overview

The **Neo4j + Jira RAG Application** is a Retrieval-Augmented Generation (RAG) system designed to import Jira tickets, build a knowledge graph representing their connections (such as epics, parent-child structures, and blockers) in Neo4j, and query this context using Claude to generate accurate answers about tickets and their relationships.

---

## 2. Architecture & Components

The application is split into three main layers:

```mermaid
graph TD
    User([User UI / Chat]) --> App[Streamlit Interface: app.py]
    App -->|Ingest / Retrieve| Loader[Neo4j Loader: neo4j_loader.py]
    App -->|Answer Generation| RAG[RAG Client: rag_client.py]
    
    Loader -->|Graph Queries| Neo4j[(Neo4j Aura / DB)]
    Loader -->|Fetch Issues| JiraAPI[Jira REST API]
    Loader -->|Read Rows| ExcelFile[Excel Ingestion]
    
    RAG -->|Prompt Completion| Claude[Claude LLM]
```

### A. Frontend Layer (`app.py`)
- Built with **Streamlit** to provide a dual-tab ingestion interface (Excel Upload and Live Jira Import).
- Contains search fields for ticket lookup by ID (with customizable link depth) and semantic text search.
- Integrates an interactive knowledge graph using a custom HTML component wrapper for the `vis-network` JavaScript library.

### B. Ingestion & Retrieval Layer (`neo4j_loader.py`)
- Interfaces with the **Neo4j Graph Database** using the official Python driver.
- Fetches live ticket data using the `jira` library or parses Excel files using `pandas`.
- Inserts nodes and relationships using optimized Cypher transactional queries.

### C. RAG Generation Layer (`rag_client.py`)
- Integrates with the **Anthropic SDK** to communicate with Claude.
- Structures retrieved ticket nodes and their linking details into a clean context prompt block.

---

## 3. Database Schema

The graph stores ticket information and links between issues using the following simple, connected node-edge model:

```mermaid
classDiagram
    class Ticket {
        ticket_id: String
        summary: String
        description: String
        status: String
        assignee: String
    }
    Ticket --> Ticket : LINKS_TO
```

### Nodes: `(:Ticket)`
Each ticket is represented by a single node with the `Ticket` label. Properties include:
- `ticket_id` (Primary Identifier / Index key)
- `summary` (Title of the ticket)
- `description` (Details / body of the ticket)
- `status` (e.g., "To Do", "In Progress", "In Review", "Resolved")
- `assignee` (Name of the assigned developer)

### Relationships: `[:LINKS_TO]`
A directed edge `(a)-[:LINKS_TO]->(b)` is created in two scenarios:
1. **Standard Issue Links**: If Ticket A blocks, relates to, or clones Ticket B in Jira.
2. **Parent/Epic Relationships**: If Ticket A has Ticket B as its parent (e.g., a Task belongs to Epic B, or a Subtask belongs to Task B).

---

## 4. Ingestion Mechanisms

The app supports two data-loading strategies:

### A. Excel Upload
Ingests data from spreadsheets containing columns for `ticket_id`, `summary`, `description`, `status`, `assignee`, and a comma-separated list of `linked_ticket_ids`.

### B. Live Jira Import
Uses JIRA API tokens to execute a JQL search query (e.g., `project = 'SCRUM'`) and fetches ticket fields:
- Standard fields: `key`, `summary`, `description`, `status.name`, `assignee.displayName`.
- **Issue Links**: Iterates through `issue.fields.issuelinks` and extracts target keys from `outwardIssue` and `inwardIssue`.
- **Hierarchy Links**: Detects `issue.fields.parent` to automatically link issues to their Epic or parent Task, constructing the project hierarchy.

---

## 5. Graph-RAG Retrieval & Generation Flow

When querying context by ticket ID:

1. **Context Extraction Query**:
   The app runs a Cypher query starting at the target `ticket_id` and traversing undirected `LINKS_TO` relationships up to `max_hops` (link depth):
   ```cypher
   MATCH (t:Ticket {ticket_id: $ticket_id})
   OPTIONAL MATCH (t)-[:LINKS_TO*1..$max_hops]-(related:Ticket)
   WITH t, collect(distinct related) AS related_tickets
   UNWIND ([t] + related_tickets) AS ticket
   WITH DISTINCT ticket
   WHERE ticket IS NOT NULL
   OPTIONAL MATCH (ticket)-[:LINKS_TO]->(linked:Ticket)
   RETURN ticket.ticket_id AS ticket_id,
          ticket.summary AS summary,
          ticket.description AS description,
          ticket.status AS status,
          ticket.assignee AS assignee,
          collect(distinct linked.ticket_id) AS linked_ticket_ids
   ORDER BY ticket_id
   ```
2. **Context Formatting**:
   The retrieved tickets and their connections are formatted into a markdown block:
   ```text
   Ticket ID: SCRUM-5
   Context from linked Jira tickets:
   [SCRUM-1]: Epic 1
   Description: Epic details...
   Status: To Do
   Assignee: Pravat Jana
   
   [SCRUM-5]: Task 2
   Description: Task details...
   Status: In Progress
   Assignee: Pravat Jana
   ```
3. **Generation**:
   The formatted context is combined with the user's question and passed to Claude using a prompt instructing the model to rely solely on the provided graph context.

---

## 6. Interactive Network Graph

Under the **Retrieve linked ticket context** section, an interactive canvas visualizes the graph structure of the retrieved context using `vis-network.js`:

- **Drag & Zoom**: Nodes can be clicked and dragged to explore layouts. Scroll wheel zooms.
- **Hover Tooltips**: Hovering over a node displays a tooltip detailing its Summary, Status, and Assignee.
- **Status Color-Coding**:
  - <span style="color:#15803D">■</span> **Forest Green** (`#15803D`): Resolved / Done / Closed
  - <span style="color:#D97706">■</span> **Warm Amber** (`#D97706`): In Progress / Started
  - <span style="color:#7C3AED">■</span> **Royal Purple** (`#7C3AED`): In Review / Testing / QA
  - <span style="color:#2B5C8F">■</span> **Muted Blue** (`#2B5C8F`): To Do / Open / Backlog
  - <span style="color:#4B5563">■</span> **Slate Gray** (`#4B5563`): Default
- **Query Highlight**: The queried ticket is visually bordered with a bright orange outline (`#ff9900`).

---

## 7. Setup & Run Instructions

### Prerequisites
- Python 3.8+
- Active Neo4j Instance (e.g., Neo4j Aura free tier or desktop)

### Installation
1. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```
2. Create your `.env` file containing database, Jira, and Claude API credentials:
   ```text
   CLAUDE_API_KEY=your-api-key
   NEO4J_URI=neo4j+s://your-instance.databases.neo4j.io
   NEO4J_USERNAME=neo4j
   NEO4J_PASSWORD=your-password
   
   JIRA_URL=https://your-domain.atlassian.net
   JIRA_USER=your-email@example.com
   JIRA_API_TOKEN=your-token
   ```

### Execution
Run the Streamlit application:
```bash
streamlit run app.py
```
Open [http://localhost:8501](http://localhost:8501) in your browser.
