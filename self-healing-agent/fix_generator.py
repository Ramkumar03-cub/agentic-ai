import os
import json
from dotenv import load_dotenv
from groq import Groq

# Load environment variables, particularly GROQ_API_KEY
load_dotenv()

class FixGenerator:
    """
    Uses the Groq API to analyze errors and generate fixes.
    """
    def __init__(self, model_name="llama-3.1-8b-instant"):
        """
        Initializes the LLM connection. Uses LLaMA-3.1 8B via Groq for speed and free tier.
        Make sure GROQ_API_KEY is set in your environment or .env file.
        """
        self.model_name = model_name
        
        # Initialize the Groq client
        # It automatically picks up the GROQ_API_KEY environment variable
        self.client = Groq()
        
    def generate_fix(self, command: str, error_message: str) -> dict:
        """
        Generates a suggested fix for the given command and error.
        Returns a dictionary with 'type' (command or patch) and 'content'.
        """
        system_prompt = (
            "You are an expert developer assistant. Analyze the error and provide a fix. "
            "You must respond with ONLY a valid JSON object, no markdown wrappers, no explanations.\n\n"
            "If the fix requires running a terminal command (like installing a package), return:\n"
            "{\"type\": \"command\", \"content\": \"pip install <package>\"}\n\n"
            "If the fix requires changing code in a file (like fixing a syntax error), return:\n"
            "{\"type\": \"patch\", \"file\": \"<absolute_path_to_file>\", \"content\": \"<entire_fixed_file_content>\"}"
        )
        
        user_prompt = f"The user ran the following command:\n{command}\n\nIt failed with this error:\n{error_message}\n\n"
        
        try:
            chat_completion = self.client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                model=self.model_name,
                temperature=0.0
            )
            
            response_text = chat_completion.choices[0].message.content.strip()
            
            # Remove any markdown JSON block wrapping if the LLM adds it anyway
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
                
            return json.loads(response_text.strip())
        except Exception as e:
            print(f"Error parsing LLM response as JSON: {e}")
            # Fallback to a basic command wrapper
            return {"type": "command", "content": f"echo 'Could not generate a valid fix. Error: {e}'"}
