import os
import json
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from neo4j_loader import Neo4jLoader
from rag_client import RAGClient

load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", os.getenv("NEO4J_USERNAME", "neo4j"))
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", os.getenv("NEO4J_PASSWORD", "password"))
CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY")
JIRA_URL = os.getenv("JIRA_URL", os.getenv("ATLASSIAN_BASE_URL", ""))
JIRA_USER = os.getenv("JIRA_USER", os.getenv("ATLASSIAN_EMAIL", ""))
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN", os.getenv("ATLASSIAN_API_TOKEN", ""))


def generate_graph_html(nodes, edges):
    nodes_json = json.dumps(nodes)
    edges_json = json.dumps(edges)
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
        <style type="text/css">
            #mynetwork {{
                width: 100%;
                height: 400px;
                border: 1px solid #3e3e3e;
                border-radius: 8px;
                background-color: #0e1117;
            }}
            body {{
                margin: 0;
                padding: 0;
                overflow: hidden;
            }}
        </style>
    </head>
    <body>
        <div id="mynetwork"></div>
        <script type="text/javascript">
            var nodes = new vis.DataSet({nodes_json});
            var edges = new vis.DataSet({edges_json});
            var container = document.getElementById('mynetwork');
            var data = {{
                nodes: nodes,
                edges: edges
            }};
            var options = {{
                nodes: {{
                    shape: 'box',
                    margin: 10,
                    font: {{
                        color: '#ffffff',
                        size: 14,
                        face: 'Inter, sans-serif'
                    }},
                    borderWidth: 2,
                    shadow: true
                }},
                edges: {{
                    arrows: {{
                        to: {{ enabled: true, scaleFactor: 0.8 }}
                    }},
                    color: {{
                        color: '#888888',
                        highlight: '#ff9900',
                        hover: '#ff9900'
                    }},
                    width: 2
                }},
                interaction: {{
                    hover: true,
                    tooltipDelay: 200
                }},
                physics: {{
                    stabilization: true,
                    barnesHut: {{
                        gravitationalConstant: -2000,
                        centralGravity: 0.3,
                        springLength: 120
                    }}
                }}
            }};
            var network = new vis.Network(container, data, options);
        </script>
    </body>
    </html>
    """


def render_knowledge_graph(context, highlight_id=None):
    nodes = []
    edges = []
    context_ids = {item["ticket_id"] for item in context}

    for item in context:
        status = item.get("status", "").lower()
        if status in ["done", "resolved", "closed"]:
            color = "#15803D"
        elif status in ["in progress", "started"]:
            color = "#D97706"
        elif status in ["in review", "testing", "qa"]:
            color = "#7C3AED"
        elif status in ["to do", "open", "backlog"]:
            color = "#2B5C8F"
        else:
            color = "#4B5563"

        # Highlight the query ticket in the graph
        border_color = "#ff9900" if highlight_id and item["ticket_id"] == highlight_id else color

        nodes.append({
            "id": item["ticket_id"],
            "label": item["ticket_id"],
            "title": f"<b>{item['ticket_id']}</b>: {item['summary']}<br>Status: {item['status']}<br>Assignee: {item['assignee']}",
            "color": {
                "background": color,
                "border": border_color,
                "highlight": {
                    "background": "#ff9900",
                    "border": "#ffffff"
                }
            }
        })

        for linked_id in item.get("linked_ticket_ids", []):
            if linked_id in context_ids:
                edges.append({
                    "from": item["ticket_id"],
                    "to": linked_id
                })

    # Render interactive graph
    st.write("### Interactive Knowledge Graph")
    html_code = generate_graph_html(nodes, edges)
    components.html(html_code, height=420)


DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)


st.set_page_config(page_title="Neo4j Jira RAG", layout="wide")

st.title("Neo4j Jira RAG Application")

with st.sidebar:
    st.header("Neo4j Settings")
    st.text_input("Neo4j URI", value=NEO4J_URI, key="neo4j_uri")
    st.text_input("Neo4j User", value=NEO4J_USER, key="neo4j_user")
    st.text_input("Neo4j Password", value=NEO4J_PASSWORD, type="password", key="neo4j_password")
    st.text_input("Claude API Key", value=CLAUDE_API_KEY or "", type="password", key="claude_api_key")

    st.header("Jira Settings")
    st.text_input("Jira URL", value=JIRA_URL, key="jira_url")
    st.text_input("Jira Username/Email", value=JIRA_USER, key="jira_user")
    st.text_input("Jira API Token", value=JIRA_API_TOKEN, type="password", key="jira_api_token")

st.write(
    "Ingest Jira tickets into Neo4j using an Excel file or directly from a live Jira instance, then ask questions or query by ticket ID."
)

neo4j_uri = st.session_state.neo4j_uri
neo4j_user = st.session_state.neo4j_user
neo4j_password = st.session_state.neo4j_password
claude_api_key = st.session_state.claude_api_key

loader = Neo4jLoader(neo4j_uri, neo4j_user, neo4j_password)
rag = RAGClient(claude_api_key)

tab_excel, tab_jira = st.tabs(["Excel Upload", "Live Jira Import"])

with tab_excel:
    uploaded_file = st.file_uploader("Upload Jira tickets Excel", type=["xlsx", "xls"])
    if uploaded_file:
        excel_path = DATA_DIR / "uploaded_tickets.xlsx"
        with open(excel_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        st.success(f"Saved uploaded file to {excel_path}")
    else:
        excel_path = None

    if st.button("Ingest Excel into Neo4j"):
        if not excel_path:
            st.error("Upload an Excel file first.")
        else:
            with st.spinner("Ingesting from Excel..."):
                try:
                    tickets = loader.load_tickets_from_excel(excel_path)
                    loader.ingest_tickets(tickets)
                    st.success(f"Successfully ingested {len(tickets)} tickets from Excel into Neo4j.")
                except Exception as e:
                    st.error(f"Failed to ingest from Excel: {e}")

with tab_jira:
    jql_query = st.text_input("Jira JQL Query", value="project = 'SCRUM' ORDER BY created DESC", key="jql_query")
    if st.button("Import from Jira and Ingest"):
        jira_url = st.session_state.jira_url
        jira_user = st.session_state.jira_user
        jira_api_token = st.session_state.jira_api_token
        
        if not jira_url or not jira_user or not jira_api_token:
            st.error("Please fill in all Jira Settings in the sidebar.")
        elif not jql_query:
            st.error("Please enter a JQL query.")
        else:
            with st.spinner("Fetching tickets from Jira and ingesting into Neo4j..."):
                try:
                    tickets = loader.load_tickets_from_jira(jira_url, jira_user, jira_api_token, jql_query)
                    loader.ingest_tickets(tickets)
                    st.success(f"Successfully fetched and ingested {len(tickets)} tickets from Jira.")
                except Exception as e:
                    st.error(f"Failed to ingest from Jira: {e}")

st.markdown("---")

st.subheader("Search or retrieve ticket context")
query_type = st.radio("Query mode", ["By ticket ID", "Text search", "Show total graph"], index=0)

if query_type == "By ticket ID":
    query_ticket_id = st.text_input("Ticket ID to retrieve")
    max_hops = st.slider("Link depth (hops)", 1, 3, 2)
    if st.button("Retrieve linked ticket context"):
        if not query_ticket_id:
            st.error("Enter a ticket ID.")
        else:
            context = loader.retrieve_ticket_context(query_ticket_id, max_hops)
            if not context:
                st.info("No linked tickets found for this ticket ID.")
            else:
                # Render interactive graph
                render_knowledge_graph(context, highlight_id=query_ticket_id)
                
                st.write("### Ticket Details")
                for item in context:
                    linked_ids = item.get("linked_ticket_ids", [])
                    linked_ids = [str(x) for x in linked_ids if x]
                    links_str = ", ".join(linked_ids)
                    links_md = f"  \n**Linked to:** {links_str}" if links_str else ""
                    st.markdown(
                        f"**{item['ticket_id']}** — {item['summary']}\n\n"
                        f"**Status:** {item['status']}  \n"
                        f"**Assignee:** {item['assignee']}  \n"
                        f"**Description:** {item['description']}"
                        f"{links_md}"
                    )
                question = st.text_area("Ask a question using this context")
                if st.button("Generate answer"):
                    if not question:
                        st.error("Enter a question.")
                    else:
                        answer = rag.generate_answer(query_ticket_id, context, question)
                        st.write("### Answer")
                        st.write(answer)

elif query_type == "Show total graph":
    with st.spinner("Fetching entire Neo4j graph..."):
        try:
            context = loader.get_all_tickets_graph()
            if not context:
                st.info("No tickets found in the Neo4j database.")
            else:
                render_knowledge_graph(context)
                
                st.write("### All Tickets Details")
                for item in context:
                    linked_ids = item.get("linked_ticket_ids", [])
                    linked_ids = [str(x) for x in linked_ids if x]
                    links_str = ", ".join(linked_ids)
                    links_md = f"  \n**Linked to:** {links_str}" if links_str else ""
                    st.markdown(
                        f"**{item['ticket_id']}** — {item['summary']}\n\n"
                        f"**Status:** {item['status']}  \n"
                        f"**Assignee:** {item['assignee']}  \n"
                        f"**Description:** {item['description']}"
                        f"{links_md}"
                    )
        except Exception as e:
            st.error(f"Failed to fetch total graph: {e}")

else:
    search_text = st.text_input("Search text")
    if st.button("Search tickets"):
        if not search_text:
            st.error("Enter search text.")
        else:
            results = loader.search_tickets(search_text)
            st.write(f"Found {len(results)} matching tickets")
            for item in results:
                st.markdown(
                    f"**{item['ticket_id']}** — {item['summary']}\n\n"
                    f"**Status:** {item['status']}  \n"
                    f"**Assignee:** {item['assignee']}  \n"
                    f"**Description:** {item['description']}"
                )

loader.close()

