import subprocess
import shlex
from typing import Tuple

class CommandRunner:
    """
    Executes CLI commands and returns their output and error streams.
    """
    
    @staticmethod
    def run(command: str) -> Tuple[bool, str, str]:
        """
        Executes a command using the subprocess module.
        
        Args:
            command (str): The CLI command to run.
            
        Returns:
            Tuple[bool, str, str]: A tuple containing:
                - success (bool): True if the command returned a 0 exit code, False otherwise.
                - stdout_text (str): Standard output from the command.
                - stderr_text (str): Standard error from the command.
        """
        try:
            # We use shell=True for convenience (pip, python, generic commands), 
            # though it should be used with caution in production.
            process = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            stdout, stderr = process.communicate()
            
            success = process.returncode == 0
            
            # If there's an error but returncode is 0, it might still have failed depending on the tool,
            # but standard Unix convention is returncode == 0 means success.
            return success, stdout, stderr

        except Exception as e:
            return False, "", str(e)
