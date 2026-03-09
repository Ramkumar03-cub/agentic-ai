import re
import os

class Toolbelt:
    """
    A collection of utilities that are exposed to the Agent for more advanced reasoning.
    """
    
    @staticmethod
    def extract_module_name(error_message: str) -> str:
        """
        Example utility to extract the missing module name from a ModuleNotFoundError.
        """
        match = re.search(r"No module named '([^']+)'", error_message)
        if match:
            return match.group(1)
        return ""

    @staticmethod
    def read_file(filepath: str) -> str:
        """
        Reads the contents of a file.
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            return f"Failed to read file {filepath}: {e}"
            
    @staticmethod
    def write_file(filepath: str, content: str) -> bool:
        """
        Writes the given content to a file, replacing its contents completely.
        """
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        except Exception as e:
            print(f"Failed to write file {filepath}: {e}")
            return False
