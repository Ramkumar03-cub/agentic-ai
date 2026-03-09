from command_runner import CommandRunner

class FixApplier:
    """
    Applies the suggested fix.
    """
    
    @staticmethod
    def apply(fix_command: str) -> bool:
        """
        Applies the fix by executing the generated shell command.
        
        Args:
            fix_command (str): The command to apply the fix.
            
        Returns:
            bool: True if the fix command is successful, False otherwise.
        """
        print(f"\n[FixApplier] Applying fix: {fix_command}")
        
        # A bit risky to auto-run LLM output, but the user has approved it.
        success, stdout, stderr = CommandRunner.run(fix_command)
        
        if success:
            print("[FixApplier] Fix applied successfully.")
            if stdout.strip():
                print(f"Output:\n{stdout}")
            return True
        else:
            print(f"[FixApplier] Failed to apply fix.")
            print(f"Error output:\n{stderr}")
            if stdout.strip():
                print(f"Standard output:\n{stdout}")
            return False
