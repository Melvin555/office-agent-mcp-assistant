from mcp_server.office_mcp_server import handle_request


def test_mcp_server_lists_tools():
    response = handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})

    assert response["id"] == 1
    assert "result" in response
    tool_names = {tool["name"] for tool in response["result"]["tools"]}
    assert "lookup_employee" in tool_names
    assert "create_ticket_draft" in tool_names


def test_mcp_server_creates_ticket_draft():
    response = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "create_ticket_draft",
            "params": {
                "title": "Fix import timeout",
                "owner": "Ben Carter",
                "priority": "High",
                "due_date": "by Friday",
                "details": "Customer import API fails for large files.",
            },
        }
    )

    ticket = response["result"]
    assert ticket["status"] == "draft"
    assert ticket["owner"] == "Ben Carter"
    assert ticket["ticket_id"].startswith("DRAFT-")
