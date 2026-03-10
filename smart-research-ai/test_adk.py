import os
from services.agent_service import run_media_agent

def run_test():
    prompt = "I want to create an educational video about gravity. Use the tools to generate it."
    print("Sending prompt to Agent:", prompt)
    response = run_media_agent(prompt)
    print("\nAGENT RESPONSE:")
    print(response)

if __name__ == '__main__':
    run_test()
