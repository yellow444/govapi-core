"""Status labels and alias format shared by Core and the local MCP bridge."""

import re


EVENT_LABELS = {
    "Create": "Created", "Submit": "Submitted", "Notify": "Notified",
    "Forward": "Forwarded", "Accept": "Accepted", "Reject": "Rejected", "Delete": "Deleted",
}
LOCAL_REFERENCE = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")
