"""
Example: LangChain integration with automatic tracing
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cortextrace_sdk import Tracer
from cortextrace_sdk.integrations import LangChainTracer


def main():
    print("CortexTrace LangChain Integration Example\n")
    
    # Initialize tracer
    tracer = Tracer(
        api_url="http://localhost:8000/api/v1",
        auto_submit=True,
    )
    
    print(f"Trace ID: {tracer.trace_id}\n")
    
    try:
        # Initialize LangChain tracer
        langchain_tracer = LangChainTracer(tracer)
        callback_handler = langchain_tracer.get_callback_handler()
        
        # Example usage with LangChain (requires langchain to be installed)
        # from langchain.chains import LLMChain
        # from langchain.llms import OpenAI
        # 
        # llm = OpenAI(temperature=0)
        # chain = LLMChain(llm=llm, prompt=prompt)
        # chain.callbacks = [callback_handler]
        # 
        # result = chain.run("What is the meaning of life?")
        
        print("LangChain integration setup complete.")
        print("To use this example, install LangChain:")
        print("  pip install langchain")
        print("\nThen uncomment the code in this file and run it.")
        
    except ImportError as e:
        print(f"Error: {e}")
        print("Install LangChain with: pip install langchain")
    
    finally:
        tracer.close()


if __name__ == "__main__":
    main()
