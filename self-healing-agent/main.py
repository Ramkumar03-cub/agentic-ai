import sys
from agent import AgentController
from dotenv import load_dotenv

def main():
    """
    Entry point for the CLI application.
    Initializes the agent and processes commands from arguments or standard input.
    """
    # Load environment variables (e.g., GROQ_API_KEY) from .env file
    load_dotenv()
    
    print("=========================================")
    print("   Self-Healing Developer Agent Started  ")
    print("=========================================")
    
    agent = AgentController()
    
    # If the user provides a command right away, e.g., "python main.py python app.py"
    if len(sys.argv) > 1:
        command = " ".join(sys.argv[1:])
        agent.run_command_with_healing(command)
    else:
        # Launch interactive loop for commands
        while True:
            try:
                command = input("\nEnter a command to run (or 'exit' to quit): ").strip()
                if not command:
                    continue
                if command.lower() in ['exit', 'quit']:
                    print("\nGoodbye!")
                    break
                
                agent.run_command_with_healing(command)
                
            except KeyboardInterrupt:
                print("\n\nExiting...")
                break

if __name__ == "__main__":
    main()
