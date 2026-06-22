import os
from typing import Dict, List
import pandas as pd
from neo4j import GraphDatabase
from dataclasses import dataclass
from jira import JIRA

@dataclass
class Ticket:
    ticket_id: str
    summary: str
    description: str
    status: str
    assignee: str
    linked_ticket_ids: List[str]

class Neo4jLoader:
    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def ingest_tickets(self, tickets: List[Ticket]):
        with self.driver.session() as session:
            session.execute_write(self._create_tickets_and_links, tickets)

    @staticmethod
    def _create_tickets_and_links(tx, tickets: List[Ticket]):
        for ticket in tickets:
            tx.run(
                "MERGE (t:Ticket {ticket_id: $ticket_id}) "
                "SET t.summary = $summary, t.description = $description, t.status = $status, t.assignee = $assignee",
                {
                    "ticket_id": ticket.ticket_id,
                    "summary": ticket.summary,
                    "description": ticket.description,
                    "status": ticket.status,
                    "assignee": ticket.assignee,
                },
            )
            for linked_id in ticket.linked_ticket_ids:
                if not linked_id:
                    continue
                tx.run(
                    "MATCH (a:Ticket {ticket_id: $ticket_id}) "
                    "MERGE (b:Ticket {ticket_id: $linked_ticket_id}) "
                    "MERGE (a)-[:LINKS_TO]->(b)",
                    {
                        "ticket_id": ticket.ticket_id,
                        "linked_ticket_id": linked_id,
                    },
                )

    def load_tickets_from_excel(self, excel_path: str) -> List[Ticket]:
        df = pd.read_excel(excel_path, dtype=str)
        df = df.fillna("")
        tickets = []
        for _, row in df.iterrows():
            linked_ids = [x.strip() for x in str(row.get("linked_ticket_ids", "")).split(",") if x.strip()]
            tickets.append(
                Ticket(
                    ticket_id=str(row["ticket_id"]).strip(),
                    summary=str(row.get("summary", "")).strip(),
                    description=str(row.get("description", "")).strip(),
                    status=str(row.get("status", "")).strip(),
                    assignee=str(row.get("assignee", "")).strip(),
                    linked_ticket_ids=linked_ids,
                )
            )
        return tickets

    def load_tickets_from_jira(self, server: str, user: str, api_token: str, jql: str) -> List[Ticket]:
        # Connect to Jira
        jira = JIRA(server=server, basic_auth=(user, api_token))
        
        # Fetch issues based on JQL query (max 100)
        issues = jira.search_issues(jql, maxResults=100)
        
        tickets = []
        for issue in issues:
            ticket_id = issue.key
            summary = issue.fields.summary or ""
            
            description = issue.fields.description
            if description is None:
                description = ""
            elif not isinstance(description, str):
                description = str(description)
                
            status = issue.fields.status.name if issue.fields.status else ""
            
            assignee = ""
            if issue.fields.assignee:
                assignee = getattr(issue.fields.assignee, "displayName", "") or getattr(issue.fields.assignee, "name", "") or ""
                
            linked_ticket_ids = []
            if hasattr(issue.fields, "issuelinks"):
                for link in issue.fields.issuelinks:
                    if hasattr(link, "outwardIssue"):
                        linked_ticket_ids.append(link.outwardIssue.key)
                    elif hasattr(link, "inwardIssue"):
                        linked_ticket_ids.append(link.inwardIssue.key)
            
            # Capture parent / Epic relationships
            if hasattr(issue.fields, "parent") and issue.fields.parent:
                linked_ticket_ids.append(issue.fields.parent.key)
            
            tickets.append(
                Ticket(
                    ticket_id=ticket_id,
                    summary=summary,
                    description=description,
                    status=status,
                    assignee=assignee,
                    linked_ticket_ids=linked_ticket_ids,
                )
            )
        return tickets

    def retrieve_ticket_context(self, ticket_id: str, max_hops: int = 2) -> List[Dict[str, str]]:
        with self.driver.session() as session:
            result = session.execute_read(self._fetch_ticket_context, ticket_id, max_hops)
            return [record for record in result]

    @staticmethod
    def _fetch_ticket_context(tx, ticket_id: str, max_hops: int):
        query = (
            "MATCH (t:Ticket {ticket_id: $ticket_id}) "
            "OPTIONAL MATCH (t)-[:LINKS_TO*1.." + str(max_hops) + "]-(related:Ticket) "
            "WITH t, collect(distinct related) AS related_tickets "
            "UNWIND ([t] + related_tickets) AS ticket "
            "WITH DISTINCT ticket "
            "WHERE ticket IS NOT NULL "
            "OPTIONAL MATCH (ticket)-[:LINKS_TO]->(linked:Ticket) "
            "RETURN ticket.ticket_id AS ticket_id, "
            "       ticket.summary AS summary, "
            "       ticket.description AS description, "
            "       ticket.status AS status, "
            "       ticket.assignee AS assignee, "
            "       collect(distinct linked.ticket_id) AS linked_ticket_ids "
            "ORDER BY ticket_id"
        )
        result = tx.run(query, ticket_id=ticket_id)
        return [record.data() for record in result]

    def search_tickets(self, query_text: str, max_results: int = 10) -> List[Dict[str, str]]:
        with self.driver.session() as session:
            result = session.execute_read(self._search_text, query_text, max_results)
            return [record for record in result]

    @staticmethod
    def _search_text(tx, query_text: str, max_results: int):
        query = (
            "MATCH (t:Ticket)"
            " WHERE toLower(t.summary) CONTAINS toLower($query_text)"
            " OR toLower(t.description) CONTAINS toLower($query_text)"
            " RETURN t.ticket_id AS ticket_id, t.summary AS summary, t.description AS description, t.status AS status, t.assignee AS assignee"
            " LIMIT $max_results"
        )
        result = tx.run(query, query_text=query_text, max_results=max_results)
        return [record.data() for record in result]

    def get_all_tickets_graph(self) -> List[Dict[str, str]]:
        with self.driver.session() as session:
            result = session.execute_read(self._fetch_all_tickets_graph)
            return [record for record in result]

    @staticmethod
    def _fetch_all_tickets_graph(tx):
        query = (
            "MATCH (ticket:Ticket) "
            "OPTIONAL MATCH (ticket)-[:LINKS_TO]->(linked:Ticket) "
            "RETURN ticket.ticket_id AS ticket_id, "
            "       ticket.summary AS summary, "
            "       ticket.description AS description, "
            "       ticket.status AS status, "
            "       ticket.assignee AS assignee, "
            "       collect(distinct linked.ticket_id) AS linked_ticket_ids "
            "ORDER BY ticket_id"
        )
        result = tx.run(query)
        return [record.data() for record in result]

