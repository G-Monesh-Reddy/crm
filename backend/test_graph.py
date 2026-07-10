import sys
import traceback
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

load_dotenv()

try:
    from agent import agent_graph
    print("Graph compiled successfully.")
    
    input_state = {
        "messages": [HumanMessage(content="Search for Jane Smith")],
        "last_tool_call_result": None
    }
    
    print("Invoking graph...")
    res = agent_graph.invoke(input_state)
    print("Success:", res)
except Exception as e:
    print("Exception occurred:")
    traceback.print_exc()
