import streamlit as st
import streamlit.components.v1 as components

# --- 1. Your Base Mermaid Diagram ---
# (This is identical to the previous code)
BASE_DIAGRAM_STRING = """
stateDiagram-v2
    state aura_orchestrator {
        direction LR
        [*] --> researcher_node
        researcher_node --> prompt_writer_node
        prompt_writer_node --> creatives_node
        creatives_node --> [*]
        creatives_node: Creatives Agent
        prompt_writer_node: Prompt Generator Agent
        researcher_node: Researcher Agent

        state researcher_node {
            [*] --> market_researcher
            [*] --> competition_analyser
            market_researcher --> insights_generator
            competition_analyser --> insights_generator
            insights_generator --> brief_generator
            insights_generator --> concept_note_generator
            concept_note_generator --> [*]
            brief_generator --> [*]
            market_researcher: Market Researcher
            competition_analyser: Competition Analyser
            insights_generator: Insights Generator
            brief_generator: Brief Generator
            concept_note_generator: Concept Generator
        }

        state creatives_node {
            [*] --> sms_generator
            [*] --> video_generator
            [*] --> image_generator
            [*] --> email_content_generator
            image_generator --> creative_image_test_agent
            creative_image_test_agent --> email_generator
            email_content_generator --> email_generator
            email_generator --> [*]
            sms_generator --> [*]
            video_generator --> [*]
            sms_generator: SMS Generator
            video_generator: Video Generator
            image_generator: Image Generator
            email_content_generator: Email Content Generator
            email_generator: Email Generator
            creative_image_test_agent: Creative Image Test & Selector
        }
    }
    aura_orchestrator: Aura Orchestrator
"""

# --- 2. List of All Node IDs from your Diagram ---
# (This is identical to the previous code)
ALL_NODE_IDS = [
    "aura_orchestrator",
    "researcher_node",
    "prompt_writer_node",
    "creatives_node",
    "market_researcher",
    "competition_analyser",
    "insights_generator",
    "brief_generator",
    "concept_note_generator",
    "sms_generator",
    "video_generator",
    "image_generator",
    "email_content_generator",
    "creative_image_test_agent",
    "email_generator"
]


# --- 3. The Styling Function ---
# (This is identical to the previous code)
def get_styled_diagram(base_diagram: str, node_name_list: list, colour: str) -> str:
    """
    Appends Mermaid styling directives to a base diagram string
    for a list of nodes.
    """
    style_definitions = []

    # Create a 'style' line for each node in the list
    for node_name in node_name_list:
        style_definitions.append(f"    style {node_name} fill:{colour}")

    style_block = "\n".join(style_definitions)

    # Append the new style block to the original diagram string
    return f"{base_diagram}\n\n{style_block}"


# --- 4. The HTML/JS Template for the Component ---
# This is the new part that uses your suggestion
def render_mermaid_chart(diagram_string: str, theme: str = 'default') -> str:
    """
    Wraps the Mermaid diagram string in a full HTML document
    that includes the Mermaid.js library and initialization script.
    """
    return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
            <script>
                // 2. Initialize Mermaid with a theme
                mermaid.initialize({{ 
                    startOnLoad: true,
                    theme: '{theme}'
                }});
            </script>
        </head>
        <body>
            <pre class="mermaid">
                {diagram_string}
            </pre>
        </body>
        </html>
    """


# --- 5. The Streamlit Application UI ---

st.set_page_config(layout="wide")
st.title("Workflow Diagram Styler 🎨 (HTML Component Method)")
st.write("Select nodes from your 'Aura Orchestrator' workflow to color them in real-time.")

# --- Sidebar Controls ---
st.sidebar.header("🖌️ Styling Controls")

selected_nodes = st.sidebar.multiselect(
    label="Select nodes to color:",
    options=ALL_NODE_IDS,
    default=["researcher_node", "creatives_node"]
)

selected_color = st.sidebar.color_picker(
    label="Select a color:",
    value="#FF4B4B"
)

# You can also add other controls, like theme
selected_theme = st.sidebar.selectbox(
    "Select Mermaid Theme:",
    ['default', 'neutral', 'dark', 'forest']
)

# --- Main Page Display ---
st.header("Dynamic Workflow Diagram")

# 1. Get the final styled diagram string
styled_diagram_string = get_styled_diagram(
    base_diagram=BASE_DIAGRAM_STRING,
    node_name_list=selected_nodes,
    colour=selected_color
)

# 2. Generate the full HTML for the component
html_content = render_mermaid_chart(
    diagram_string=styled_diagram_string,
    theme=selected_theme
)

# 3. Render the chart using the HTML component
# We set a height to ensure it displays correctly.
# scrolling=True allows you to scroll if the diagram is very large.
components.html(html_content, height=800, scrolling=True)

# Add an expander to show the raw generated code
with st.expander("Show Generated Mermaid Code (for <pre> block)"):
    st.code(styled_diagram_string, language="text")