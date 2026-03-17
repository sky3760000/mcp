
# LangGraph + MCP + SQLite + Ollama Demo

This project demonstrates:
- 2 MCP servers connected to a SQLite database
- LangGraph agent
- Ollama LLM
- Agent querying the MCP tools

## 1. Install Ollama
Download from:
https://ollama.com

Verify installation:
```
ollama --version
```

## 2. Pull a lightweight model
```
ollama pull phi3:mini
```

## 3. Install Python dependencies
```
pip install -r requirements.txt
```

## 4. Setup database
```
python setup_db.py
```

## 5. Start MCP servers

Terminal 1:
```
python mcp_users.py
```

Terminal 2:
```
python mcp_orders.py
```

## 6. Run the LangGraph agent

Terminal 3:
```
python agent.py
```

## Example questions
```
show all users
what orders exist
```
