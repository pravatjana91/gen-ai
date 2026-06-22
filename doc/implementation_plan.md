# Interactive Neo4j Graph Visualization in UI

## User Review Required

> [!NOTE]
> We will add an interactive **Neo4j Network Graph** visualization directly inside the Streamlit UI.
> To keep the app fast and dependency-free (avoiding bulky third-party Python visualizers), we will render the graph using a vanilla HTML/JS integration with [vis-network](https://github.com/visjs/vis-network) loaded from a CDN.

> [!TIP]
> The graph will automatically color-code ticket nodes by status (e.g., green for Done/Resolved, orange for In Progress, purple for In Review, and blue for To Do) and support interactive dragging, zooming, and tooltips displaying the ticket summary on hover.

## Proposed Changes

### [User Interface](file:///c:/Users/prava/git/Test/app.py)

We will modify [app.py](file:///c:/Users/prava/git/Test/app.py) to generate the graph data (nodes and edges) and display the interactive canvas.

#### [MODIFY] [app.py](file:///c:/Users/prava/git/Test/app.py)
- **`Retrieve linked ticket context` UI section**: 
  - Parse the context returned by `loader.retrieve_ticket_context` into JSON-serializable node and edge lists.
  - Render an HTML container containing `vis-network` inside `st.components.v1.html`.
  - Color-code nodes dynamically:
    - **Open / To Do / Backlog**: `#2B5C8F` (Muted blue)
    - **In Progress**: `#D97706` (Warm amber)
    - **In Review / Testing**: `#7C3AED` (Royal purple)
    - **Resolved / Done**: `#15803D` (Forest green)
    - **Others**: `#4B5563` (Slate gray)

## Verification Plan

### Manual Verification
- Start the Streamlit app and navigate to **Retrieve linked ticket context**.
- Retrieve context for `SCRUM-5`.
- Verify that a canvas renders above or below the text list of tickets, showing `SCRUM-5`, `SCRUM-1`, `SCRUM-2`, and `SCRUM-4` arranged in a web, with arrows pointing from the tasks to the parent Epic (`SCRUM-1`).
- Hover over nodes to see tooltips and drag them around to check physics and zoom.
