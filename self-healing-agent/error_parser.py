class ErrorParser:
    """
    Extracts and normalizes error logs from failed commands.
    """
    
    @staticmethod
    def parse(stderr: str, stdout: str) -> str:
        """
        Extracts the most relevant error message details.
        
        Args:
            stderr (str): The standard error output.
            stdout (str): The standard output.
            
        Returns:
            str: A formatted string focusing on the error cause.
        """
        # In many systems (like Python), the Traceback or the error is in stderr.
        # Sometimes tools write errors to stdout.
        full_error = stderr if stderr.strip() else stdout
        
        if not full_error.strip():
            return "No clear error message detected in standard outputs."
            
        lines = full_error.strip().split('\n')
        
        # Simple heuristic: Take the last 15 lines where traceback ends
        summarized_error = '\n'.join(lines[-15:])
        
        return summarized_error
