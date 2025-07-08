# User Isolation Coral Server

A multi-tenant implementation of the Coral Protocol server with complete user isolation, enabling independent agent ecosystems for different users while sharing the same server infrastructure.

## 🌟 What is Coral Protocol?

Coral Protocol is a framework for building multi-agent systems where AI agents can communicate, collaborate, and coordinate through a centralized server. Agents can:
- Create and participate in conversation threads
- Send messages and mentions to other agents
- Use tools and resources through the Model Context Protocol (MCP)
- Coordinate complex workflows across multiple AI agents

## 🔒 Multi-User Isolation Features

This implementation extends the original Coral server with complete user isolation:

✅ **User ID Authentication**: Agents authenticate with `X-User-ID` header  
✅ **Scoped Agent Access**: Users only see their own agents via `list_agents`  
✅ **Thread Isolation**: Users cannot access other users' conversation threads  
✅ **Message Privacy**: Cross-user message sending is blocked  
✅ **Independent Ecosystems**: Each user operates in their own agent environment  

## 🏗️ Architecture

### Server Components
- **Kotlin-based Coral Server**: Handles agent registration, threading, and message routing
- **User Isolation Layer**: Filters all operations by user ID
- **MCP Integration**: Provides tools for agent communication and coordination

### Agent Components  
- **Interface Agents**: Handle user interaction and coordination
- **Specialized Agents**: Perform specific tasks (e.g., news fetching, data processing)
- **LangChain Integration**: AI-powered agent decision making and tool usage

## 🚀 Quick Start

### 1. Prerequisites
```bash
# Java 17+ for Coral server
sudo apt install openjdk-17-jdk

# Python 3.11+ for agents
sudo apt install python3.11 python3.11-pip python3.11-venv

# Git for cloning
sudo apt install git
```

### 2. Build and Run Server
```bash
# Clone repository
git clone https://github.com/MarkAustinGrow/User-Isolation-Coral-Server.git
cd User-Isolation-Coral-Server

# Build server
./gradlew build

# Run server
java -jar build/libs/coral-server-*.jar
```

### 3. Set Up Agent Environment
```bash
# Create Python environment
python3.11 -m venv coral-env
source coral-env/bin/activate

# Install dependencies
pip install -r examples/langchain/requirements.txt

# Configure API keys
cp examples/langchain/.env_sample examples/langchain/.env
# Edit .env with your OPENAI_API_KEY and WORLD_NEWS_API_KEY
```

## 🧪 Testing Multi-User Isolation

### Test Scenario: Two Independent User Ecosystems

**User1 Ecosystem:**
```bash
# Terminal 1: User1 Interface Agent
cd examples/langchain
python 0_langchain_interface.py

# Terminal 2: User1 News Agent
python 1_langchain_world_news_agent.py
```

**User2 Ecosystem:**
```bash
# Terminal 3: User2 Interface Agent
python 0_langchain_interface-Copy.py

# Terminal 4: User2 News Agent  
python 1_langchain_world_news_agent-Copy.py
```

### Expected Test Results

1. **Agent Isolation Test:**
   - User1 interface: `list agents` → Shows only `user_interface_agent` and `world_news_agent`
   - User2 interface: `list agents` → Shows only `user_interface_agent_user2` and `world_news_agent_user2`

2. **Communication Test:**
   - User1 → User1 news agent: ✅ Works (same user)
   - User1 → User2 news agent: ❌ Blocked (cross-user)

3. **Thread Isolation Test:**
   - User1 cannot access User2's conversation threads
   - User2 cannot access User1's conversation threads

## 🔧 Creating Agents for New Users

### Step 1: Copy Agent Templates
```bash
# For user3
cp examples/langchain/0_langchain_interface.py examples/langchain/0_langchain_interface_user3.py
cp examples/langchain/1_langchain_world_news_agent.py examples/langchain/1_langchain_world_news_agent_user3.py
```

### Step 2: Update Configuration

**Interface Agent (`0_langchain_interface_user3.py`):**
```python
# Update these lines:
"headers": {"X-User-ID": "user3"},
"agentId": "user_interface_agent_user3", 
"agentDescription": "You are user_interaction_agent for user3..."
```

**News Agent (`1_langchain_world_news_agent_user3.py`):**
```python
# Update these lines:
"headers": {"X-User-ID": "user3"},
"agentId": "world_news_agent_user3",
"agentDescription": "You are world_news_agent for user3..."
```

## 🌐 Production Deployment

### Linode/Cloud Deployment
```bash
# Update base URL in all agent files:
base_url = "http://YOUR_SERVER_IP:5555/devmode/exampleApplication/privkey/session1/sse"

# Configure firewall
sudo ufw allow 5555
sudo ufw enable

# Use process manager (systemd/supervisor) for production
```

### Security Considerations
- Use reverse proxy (nginx) with SSL certificates
- Implement proper authentication mechanisms  
- Secure API keys in environment variables
- Monitor and log user activities

## 📊 Performance Optimizations

- **Reduced OpenAI Calls**: Agents only call AI when processing actual requests
- **Efficient Waiting**: Direct tool calls for mention waiting (no AI overhead)
- **Resource Isolation**: Each user's agents operate independently
- **Scalable Architecture**: Add new users without affecting existing ones

## 🛠️ Technical Implementation Details

### User Isolation Mechanism
1. **Header Extraction**: `X-User-ID` header parsed from all requests
2. **Database Filtering**: All queries filtered by `userId` field
3. **Tool Scoping**: Agent tools only return user-specific data
4. **Access Control**: Cross-user operations blocked at server level

### Agent Communication Flow
1. Agent registers with user-specific ID
2. Agent waits for mentions using `wait_for_mentions` tool
3. When mentioned, agent processes request and responds
4. All operations scoped to the agent's user ID

## 🤝 Contributing

This implementation demonstrates complete multi-user isolation for Coral Protocol servers. Feel free to extend with additional agent types, tools, or user management features.

## 📄 License

Based on the original Coral Protocol implementation. See LICENSE file for details.
