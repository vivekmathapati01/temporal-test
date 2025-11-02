import streamlit as st
from streamlit_flow import streamlit_flow
from streamlit_flow.elements import StreamlitFlowNode, StreamlitFlowEdge
from streamlit_flow.layouts import TreeLayout
from streamlit_flow.state import StreamlitFlowState

st.header("Campaign Workflow — Flow Representation")

# Define workflow steps (id, label, position)
WORKFLOW_STEPS = [
    {"id": "start", "label": "Start", "pos": (100, 50)},
    {"id": "research", "label": "Research (brief/concept/insights)", "pos": (100, 170)},
    {"id": "human_approval", "label": "Human Approval", "pos": (100, 290)},
    {"id": "prompt_writer", "label": "Prompt Writer", "pos": (100, 410)},
    {"id": "creatives", "label": "Creatives (email/images/sms)", "pos": (100, 530)},
    {"id": "completed", "label": "Completed", "pos": (100, 650)},
]

# Status -> color mapping for node styles
STATUS_COLORS = {
    "pending": "#D3D3D3",            # light gray
    "running": "#FFD54F",            # amber
    "waiting_for_approval": "#FFB74D", # orange
    "completed": "#9CCC65",          # green
    "failed": "#EF5350",             # red
}

# Initialize session state for workflow statuses
if "workflow_statuses" not in st.session_state:
    # default statuses
    st.session_state["workflow_statuses"] = {
        "start": "completed",
        "research": "pending",
        "human_approval": "pending",
        "prompt_writer": "pending",
        "creatives": "pending",
        "completed": "pending",
    }

# Helper to build node style from status
def node_style_for_status(status: str) -> dict:
    color = STATUS_COLORS.get(status, STATUS_COLORS["pending"])
    return {
        "background": color,
        "border": "1px solid #444",
        "borderRadius": "6px",
        "padding": "8px",
        "color": "#222",
        "width": "260px",
    }

# Build nodes and edges based on current session state
nodes = []
edges = []
for step in WORKFLOW_STEPS:
    sid = step["id"]
    label = step["label"]
    pos = step["pos"]
    status = st.session_state["workflow_statuses"].get(sid, "pending")
    style = node_style_for_status(status)

    # streamlit_flow StreamlitFlowNode expects 'data' to have 'content'
    node = StreamlitFlowNode(id=sid, pos=pos, data={"content": f"{label}\n\nStatus: {status}"}, style=style)
    nodes.append(node)

# Connect steps linearly
for i in range(len(WORKFLOW_STEPS) - 1):
    a = WORKFLOW_STEPS[i]["id"]
    b = WORKFLOW_STEPS[i + 1]["id"]
    edges.append(StreamlitFlowEdge(id=f"e-{a}-{b}", source=a, target=b, animated=(st.session_state["workflow_statuses"].get(b) == "running")))

# Build state and render component
state = StreamlitFlowState(nodes=nodes, edges=edges)
col1, col2 = st.columns([3, 1])
with col1:
    st.subheader("Campaign flow")
    updated_state = streamlit_flow("campaign_flow", state, height=760, layout=TreeLayout(direction="down"))

with col2:
    st.subheader("Controls")
    step_options = [s["label"] for s in WORKFLOW_STEPS]
    step_map = {s["label"]: s["id"] for s in WORKFLOW_STEPS}

    sel_label = st.selectbox("Step", step_options)
    sel_id = step_map[sel_label]
    sel_status = st.selectbox("Set status to:", list(STATUS_COLORS.keys()), index=list(STATUS_COLORS.keys()).index(st.session_state["workflow_statuses"].get(sel_id, "pending")))

    if st.button("Update status"):
        st.session_state["workflow_statuses"][sel_id] = sel_status
        st.experimental_rerun()

    st.markdown("---")
    st.subheader("Legend")
    for k, v in STATUS_COLORS.items():
        st.markdown(f"<div style='display:flex;align-items:center'><div style='width:18px;height:18px;background:{v};border:1px solid #444;margin-right:8px'></div><div>{k}</div></div>", unsafe_allow_html=True)

    st.markdown("---")
    st.subheader("State (debug)")
    st.write(st.session_state["workflow_statuses"])

# If the component returned an updated state (user moved/edited nodes), persist it
if updated_state is not None:
    try:
        # updated_state is a StreamlitFlowState-like object (from the component), convert nodes back
        # and update positions in WORKFLOW_STEPS (non-persistent here) or just show the returned state
        st.write("Component returned updated state:")
        st.json(updated_state)  # show returned value for debugging
    except Exception:
        pass
