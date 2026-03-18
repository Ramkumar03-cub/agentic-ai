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
        import re
        
        # 1. Regex to find any Python file path mentioned in the error trace or command
        file_paths = set()
        
        # Match typical traceback file quotes: File "C:\path\to\script.py"
        tb_matches = re.findall(r'File "([^"]+\.py)"', error_message)
        file_paths.update(tb_matches)
        
        # Match standalone python execution commands: python script.py
        cmd_matches = re.findall(r'([a-zA-Z0-9_.\-\\]+\.py)', command)
        file_paths.update(cmd_matches)
        
        # 2. Extract contents of the files to provide full context to the LLM
        file_context = ""
        for path in file_paths:
            # Clean up the path just in case
            clean_path = path.strip()
            if os.path.exists(clean_path):
                try:
                    with open(clean_path, "r", encoding="utf-8") as f:
                        code = f.read()
                        file_context += f"\n\n--- Source Code for {clean_path} ---\n{code}\n----------------------------------\n"
                except Exception as e:
                    file_context += f"\n\n--- Source Code for {clean_path} ---\n[Warning: Could not read file: {e}]\n----------------------------------\n"

        system_prompt = (
            "You are an expert developer assistant. Analyze the error and provide a fix. "
            "You must respond with ONLY a valid JSON object, no markdown wrappers, no explanations.\n"
            "CRITICAL: Any code or multi-line text inside JSON string values MUST have newlines properly escaped as \\n. Do not output literal newlines inside JSON strings.\n\n"
            "If the fix requires running a terminal command (like installing a package), return:\n"
            "{\"explanation\": \"<short explanation of why this error happened and how scanning to fix it>\", \"type\": \"command\", \"content\": \"pip install <package>\"}\n\n"
            "If the fix requires changing code in one or more files (like fixing a logic or syntax error), return:\n"
            "{\"explanation\": \"<short explanation of the bug>\", \"type\": \"patch\", \"patches\": [{\"file\": \"<absolute_path_to_file>\", \"content\": \"<entire_fixed_file_content_with_escaped_newlines>\"}]}"
        )
        
        user_prompt = f"The user ran the following command:\n{command}\n\nIt failed with this error:\n{error_message}\n\n"
        if file_context:
            user_prompt += f"Here is the full source code for the files involved in the error. Read this carefully to find the logic bugs:\n{file_context}\n"
            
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
                
            return json.loads(response_text.strip(), strict=False)
        except Exception as e:
            print(f"Error parsing LLM response as JSON: {e}")
            print(f"Raw LLM Response was: {response_text}")
            # Fallback to a basic command wrapper
            return {"type": "command", "content": f"echo 'Could not generate a valid fix. Error: {e}'"}
