import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from utils.response_utils import fetch_response_text

# Load environment variables
load_dotenv()

# Define a tool for the agent to use
@tool
def calculate(expression: str) -> str:
    """Evaluate a mathematical expression. Use this for all math operations."""
    try:
        # Note: eval is used here for demonstration only.
        # In a real app, use a safe math evaluation library.
        result = eval(expression)
        return str(result)
    except Exception as e:
        return f"Error evaluating expression: {e}"

def main():
    # Check for API key
    if not os.environ.get("GEMINI_API_KEY"):
        print("Error: GEMINI_API_KEY is not set. Please add it to your .env file.")
        return

    print("=== Quest 2: Think, Act, Observe! (ReAct Loop) ===")
    
    # 1. Setup LLM and Tools
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
    tools = [calculate]
    llm_with_tools = llm.bind_tools(tools)
    
    # System prompt to encourage the ReAct (Reasoning + Acting) behavior
    system_prompt = SystemMessage(
        content="""You are a helpful reasoning assistant. 
Whenever you are asked a question, you should think step-by-step. 
If you need to perform calculations, you MUST use the 'calculate' tool. 
Always explain your reasoning before using a tool, and once you have the final result, provide the final answer."""
    )
    
    user_query = "What is (45 * 8) + 32, and then what is half of that result?"
    print(f"User: {user_query}\n")
    
    # Initialize message history
    messages = [system_prompt, HumanMessage(content=user_query)]
    
    # Set a maximum number of steps to prevent infinite loops
    max_iterations = 5
    step = 1
    
    # 2. The ReAct Loop (Thought -> Action -> Observation)
    while step <= max_iterations:
        print(f"--- Step {step} ---")
        
        # THOUGHT (and potentially ACTION)
        print("[Agent is thinking...]")
        response = llm_with_tools.invoke(messages)
        messages.append(response)
        
        # If the LLM returns text, it's sharing its "Thought"
        response_text = fetch_response_text(response)
        if response_text:
            print(f"Thought: {response_text}")
            
        # Check if the LLM decided to take an ACTION (call a tool)
        if not response.tool_calls:
            print("\n[Final Answer Reached!]")
            print(f"Answer: {response_text}")
            break
            
        # ACTION & OBSERVATION
        for tool_call in response.tool_calls:
            print(f"Action: Calling '{tool_call['name']}' with inputs {tool_call['args']}")
            
            # Execute the tool
            if tool_call['name'] == "calculate":
                observation = calculate.invoke(tool_call['args'])
            else:
                observation = "Unknown tool."
                
            print(f"Observation: {observation}\n")
            
            # Feed the OBSERVATION back to the LLM
            messages.append(ToolMessage(
                content=str(observation),
                tool_call_id=tool_call['id']
            ))
            
        step += 1
        
    if step > max_iterations:
        print("\n[Agent reached maximum steps without finishing.]")

if __name__ == "__main__":
    main()
