import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

import sys
from src.workflows.main_workflow import run_workflow

def main():
    print("Agentic AI System Initialized")
    
    if len(sys.argv) > 1:
        topic = sys.argv[1]
    else:
        topic = input("Enter a topic for market research and outreach: ")
    
    if not topic:
        print("Topic is required.")
        return

    result = run_workflow(topic)
    print("\n\n########################")
    print("## WORKFLOW COMPLETE ##")
    print("########################\n")
    print(result)

if __name__ == "__main__":
    main()
