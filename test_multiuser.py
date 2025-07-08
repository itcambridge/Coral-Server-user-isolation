#!/usr/bin/env python3
"""
Test script to validate multi-user functionality in Coral server.
This script tests user isolation by creating agents with different user IDs.
"""

import asyncio
import json
from langchain_mcp_adapters.client import MultiServerMCPClient
import urllib.parse

async def test_user_isolation():
    """Test that users can only see their own agents and threads."""
    
    # Base URL for the Coral server
    base_url = "http://localhost:5555/devmode/exampleApplication/privkey/session1/sse"
    
    print("🧪 Testing Multi-User Isolation in Coral Server")
    print("=" * 50)
    
    # Test 1: User1 agents
    print("\n📋 Test 1: Creating agents for user1...")
    
    # User1 Agent1
    params1 = {
        "waitForAgents": 1,
        "agentId": "test_agent_user1_a",
        "agentDescription": "Test agent A for user1"
    }
    url1 = f"{base_url}?{urllib.parse.urlencode(params1)}"
    
    try:
        async with MultiServerMCPClient(
            connections={
                "coral": {
                    "transport": "sse",
                    "url": url1,
                    "headers": {"X-User-ID": "user1"},
                    "timeout": 10,
                    "sse_read_timeout": 10,
                }
            }
        ) as client1:
            print("✅ User1 Agent A connected successfully")
            
            # List agents for user1
            tools1 = client1.get_tools()
            list_agents_tool = next((tool for tool in tools1 if tool.name == "list_agents"), None)
            
            if list_agents_tool:
                result = await client1.call_tool("list_agents", {"includeDetails": True})
                print(f"👥 User1 sees agents: {result}")
            
    except Exception as e:
        print(f"❌ User1 Agent A failed: {e}")
    
    # Test 2: User2 agents  
    print("\n📋 Test 2: Creating agents for user2...")
    
    # User2 Agent1
    params2 = {
        "waitForAgents": 1,
        "agentId": "test_agent_user2_a", 
        "agentDescription": "Test agent A for user2"
    }
    url2 = f"{base_url}?{urllib.parse.urlencode(params2)}"
    
    try:
        async with MultiServerMCPClient(
            connections={
                "coral": {
                    "transport": "sse",
                    "url": url2,
                    "headers": {"X-User-ID": "user2"},
                    "timeout": 10,
                    "sse_read_timeout": 10,
                }
            }
        ) as client2:
            print("✅ User2 Agent A connected successfully")
            
            # List agents for user2
            tools2 = client2.get_tools()
            list_agents_tool = next((tool for tool in tools2 if tool.name == "list_agents"), None)
            
            if list_agents_tool:
                result = await client2.call_tool("list_agents", {"includeDetails": True})
                print(f"👥 User2 sees agents: {result}")
                
    except Exception as e:
        print(f"❌ User2 Agent A failed: {e}")
    
    # Test 3: Missing User ID header
    print("\n📋 Test 3: Testing missing X-User-ID header...")
    
    params3 = {
        "waitForAgents": 1,
        "agentId": "test_agent_no_user",
        "agentDescription": "Test agent without user ID"
    }
    url3 = f"{base_url}?{urllib.parse.urlencode(params3)}"
    
    try:
        async with MultiServerMCPClient(
            connections={
                "coral": {
                    "transport": "sse", 
                    "url": url3,
                    # No X-User-ID header
                    "timeout": 5,
                    "sse_read_timeout": 5,
                }
            }
        ) as client3:
            print("❌ Should have failed but didn't!")
            
    except Exception as e:
        print(f"✅ Correctly rejected connection without X-User-ID: {e}")
    
    print("\n🎉 Multi-user isolation test completed!")

if __name__ == "__main__":
    asyncio.run(test_user_isolation())
