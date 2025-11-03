# UI3 - Aura Campaign Workflow Dashboard

Enhanced multi-page Streamlit application for managing Temporal workflows with comprehensive monitoring and control capabilities.

## 🆕 New Features

### 1. **Workflow Dashboard** (Main Page)
- 📊 View all Temporal workflows in one place
- 🔍 Filter by status, workflow type, or search by ID
- 🔄 Auto-refresh capability (10-second intervals)
- 🛑 Quick terminate/cancel actions for running workflows
- 👁️ Direct access to workflow details

### 2. **Start New Workflow** (Page 1)
- 🚀 Launch new campaign workflows
- ⏱️ Real-time progress monitoring with fragment-based updates
- 💬 Human-in-the-loop approval workflow
- 📝 View all workflow outputs (research, prompts, creatives)

### 3. **Workflow Viewer** (Page 2)
- 👁️ Detailed view of individual workflows
- 🔄 Real-time status monitoring
- 🛑 Terminate or cancel workflows
- 🌐 Quick link to Temporal UI
- 📊 Full progress tracking

## 📁 File Structure

```
ui3/
├── workflow_dashboard.py         # Main entry point - Dashboard
├── app.py                        # Original single-page app (preserved)
├── temporal_service.py           # Temporal client service layer
├── ui_components.py              # Reusable UI components
├── pages/
│   ├── 1_Start_New_Workflow.py  # Create new workflows
│   └── 2_Workflow_Viewer.py     # View workflow details
└── README.md                     # This file
```

## 🚀 How to Run

### New Multi-Page Dashboard (Recommended)
```bash
streamlit run ui3/workflow_dashboard.py
```

### Original Single-Page App (Still Available)
```bash
streamlit run ui3/app.py
```

## 📖 Usage Guide

### Dashboard Page

**Starting the App:**
1. Run: `streamlit run ui3/workflow_dashboard.py`
2. You'll see all active and completed workflows

**Features:**
- **Refresh Button**: Manually refresh workflow list
- **Auto-refresh Checkbox**: Enable 10-second auto-refresh
- **Filters**: Filter by status (RUNNING, COMPLETED, FAILED, etc.)
- **Search**: Search workflows by ID
- **View Details**: Click to see full workflow progress
- **Terminate/Cancel**: Stop running workflows

### Start New Workflow

**From Dashboard:**
1. Click "Start New Workflow" in the sidebar
2. Enter initial user input (optional)
3. Click "Start Campaign Workflow"
4. Monitor real-time progress with automatic updates

**Features:**
- Auto-generated unique campaign IDs
- Real-time progress updates (every 3 seconds)
- Human approval workflow support
- View research, prompts, and creatives as they're generated
- Return to dashboard when complete

### Workflow Viewer

**Accessing:**
1. From dashboard, click "👁️ View Details" on any workflow
2. View complete workflow status and outputs

**Features:**
- Real-time status monitoring
- Approve/reject/request changes (for waiting workflows)
- Terminate or cancel workflow
- Direct link to Temporal UI
- Auto-refresh every 3 seconds

## ⚙️ Configuration

All Temporal settings are managed through `config/temporal_config.py`:

```python
from config.temporal_config import get_temporal_config

config = get_temporal_config()
# Access: config.server_address, config.namespace, etc.
```

### Key Settings:
- **Server Address**: `localhost:7233` (dev default)
- **Namespace**: `default`
- **Task Queue**: `aura-campaign-task-queue`
- **Poll Interval**: `3s` (configurable)

See `config/README.md` for detailed configuration options.

## 🔄 Workflow States

The dashboard displays these workflow states:

| Status | Emoji | Description |
|--------|-------|-------------|
| RUNNING | 🟢 | Workflow is currently executing |
| COMPLETED | ✅ | Workflow finished successfully |
| FAILED | ❌ | Workflow encountered an error |
| TERMINATED | 🛑 | Workflow was terminated by user |
| CANCELED | ⚠️ | Workflow was canceled (graceful) |
| TIMED_OUT | ⏱️ | Workflow exceeded timeout |
| CONTINUED_AS_NEW | 🔄 | Workflow continued as new execution |

## 🛠️ API Reference

### Temporal Service Methods

**Workflow Management:**
```python
from ui3.temporal_service import (
    list_workflows,           # List all workflows
    get_workflow_handle,      # Get handle for existing workflow
    start_workflow,           # Start new workflow
    terminate_workflow,       # Force terminate workflow
    cancel_workflow,          # Gracefully cancel workflow
    query_progress,           # Query workflow progress
    send_signal               # Send signal to workflow
)
```

**Usage Examples:**
```python
# List all workflows
workflows = list_workflows(page_size=100)

# Get workflow handle
handle = get_workflow_handle(workflow_id="aura-campaign-123", run_id="abc-def")

# Terminate workflow
success = terminate_workflow(workflow_id="aura-campaign-123", reason="Manual termination")

# Query progress
progress = query_progress(handle)
```

### UI Components

**Rendering Functions:**
```python
from ui3.ui_components import (
    render_research_results,    # Display research outputs
    render_prompts_results,     # Display prompt outputs
    render_creatives_results,   # Display creative outputs
    render_approval_form,       # Human approval form
    render_workflow_status,     # Status indicator
    check_and_display_completion  # Completion check
)
```

## 🎨 Customization

### Changing Poll Interval

Update in `config/temporal_config.py` or via environment variable:
```bash
export POLL_INTERVAL_SECONDS=5
```

### Changing Page Layout

Modify page configuration in each file:
```python
st.set_page_config(
    page_title="Your Title",
    page_icon="🎯",
    layout="wide"  # or "centered"
)
```

### Adding New Pages

1. Create new file in `ui3/pages/` directory
2. Name it with number prefix: `3_Your_Page.py`
3. It will automatically appear in the sidebar

## 🔍 Troubleshooting

### Workflows not appearing
- **Check Temporal server**: Verify `localhost:7233` is accessible
- **Verify namespace**: Ensure correct namespace in config
- **Check network**: Use Temporal CLI to list workflows

### Auto-refresh not working
- **Browser compatibility**: Ensure modern browser
- **Streamlit version**: Update to latest: `pip install --upgrade streamlit`
- **Fragment support**: Requires Streamlit >= 1.33.0

### Workflow details not loading
- **Query support**: Workflow must implement `get_progress` query
- **Permissions**: Check Temporal namespace permissions
- **Workflow state**: Completed workflows may not respond to queries

## 📊 Performance Tips

1. **Limit page size**: Adjust `list_workflows(page_size=50)` for large deployments
2. **Disable auto-refresh**: Turn off when not actively monitoring
3. **Use filters**: Narrow down workflow list with status/type filters
4. **Close unused tabs**: Each browser tab maintains its own connection

## 🔐 Security Considerations

1. **Network access**: Ensure Temporal server is properly secured
2. **Authentication**: Configure Temporal TLS/auth if needed
3. **Permissions**: Use proper namespace access controls
4. **Environment variables**: Never commit `.env` files

## 🆚 Comparison with Original App

| Feature | Original (app.py) | New Dashboard |
|---------|------------------|---------------|
| Start workflow | ✅ | ✅ |
| Monitor single workflow | ✅ | ✅ |
| List all workflows | ❌ | ✅ |
| Filter/search workflows | ❌ | ✅ |
| View any workflow | ❌ | ✅ |
| Terminate workflows | ❌ | ✅ |
| Multi-page navigation | ❌ | ✅ |
| Auto-refresh dashboard | ❌ | ✅ |

## 📝 Development

### Adding New Features

1. **Service Layer** (`temporal_service.py`):
   - Add new Temporal client methods
   - Keep async/sync wrappers

2. **UI Layer** (`ui_components.py`):
   - Add rendering functions
   - Keep components pure (data in, UI out)

3. **Pages** (`pages/*.py`):
   - Create new page files
   - Import from service and UI layers
   - Use fragments for auto-refresh

### Code Organization

```
Service Layer → UI Components → Pages
   (Logic)        (Rendering)    (Orchestration)
```

## 🐛 Known Issues

1. **Fragment limitations**: Fragments can't modify session state directly
2. **Page navigation**: `st.switch_page()` causes full reload
3. **Large workflow lists**: Performance degrades above 500 workflows

## 🚀 Future Enhancements

- [ ] Workflow execution history graph
- [ ] Bulk workflow operations
- [ ] Export workflow data (CSV/JSON)
- [ ] Advanced filtering (date ranges, execution time)
- [ ] Workflow retry functionality
- [ ] Custom workflow templates
- [ ] Notifications for workflow events

## 📞 Support

For issues or questions:
1. Check this README
2. Review `config/README.md` for configuration issues
3. Check Temporal server logs
4. Contact the platform team

## 🔗 Links

- **Temporal Documentation**: https://docs.temporal.io/
- **Streamlit Documentation**: https://docs.streamlit.io/
- **Temporal UI**: http://localhost:8080 (default dev)