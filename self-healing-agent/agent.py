import json
import os
from command_runner import CommandRunner
from error_parser import ErrorParser
from fix_generator import FixGenerator
from fix_applier import FixApplier

class AgentController:
    """
    Main orchestrator for the Self-Healing Developer Agent.
    Handles the Observe -> Reason -> Act loop.
    """
    def __init__(self):
        self.runner = CommandRunner()
        self.parser = ErrorParser()
        self.generator = FixGenerator()
        self.applier = FixApplier()
        self.history_file = "history.json"
        
    def log_history(self, command: str, status: str, error: str = "", fix: str = ""):
        """Logs the command execution and healing activity to a file."""
        import datetime
        record = {
            "timestamp": datetime.datetime.now().isoformat(),
            "command": command,
            "status": status,
            "error": error,
            "fix": fix
        }
        
        history = []
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, "r") as f:
                    content = f.read()
                    if content.strip():
                        history = json.loads(content)
            except Exception:
                pass
                
        history.append(record)
        
        with open(self.history_file, "w") as f:
            json.dump(history, f, indent=4)
        
    def run_command_with_healing(self, command: str):
        """
        Runs a command, catches any errors, generates a fix, and recursively heals.
        """
        from termcolor import colored
        print(colored(f"\nRunning command: {command}", "blue", attrs=["bold"]))
        success, stdout, stderr = self.runner.run(command)
        
        if success:
            print(colored("\n[OK] Command executed successfully!", "green", attrs=["bold"]))
            if stdout.strip():
                print(stdout)
            self.log_history(command, "Success")
            return True
            
        print(colored("\n[FAIL] Command failed! Detecting error...", "red", attrs=["bold"]))
        error_msg = self.parser.parse(stderr, stdout)
        print(colored(f"\n--- Error detected ---\n{error_msg}\n----------------------\n", "red"))
        
        print(colored("[LLM] Analyzing error and generating fix...", "magenta", attrs=["bold"]))
        try:
            suggested_fix = self.generator.generate_fix(command, error_msg)
            # Ensure we got a dictionary back
            if not isinstance(suggested_fix, dict):
                print(colored("[ERROR] Internal error: LLM didn't return a structured dictionary.", "red"))
                self.log_history(command, "Error", error_msg, "Internal Error Parser")
                return False
        except Exception as e:
            print(colored(f"Failed to query LLM for a fix: {e}", "red", attrs=["bold"]))
            print(colored("Ensure GROQ_API_KEY is properly set in the environment.", "yellow"))
            self.log_history(command, "Error", error_msg, "API/LLM Error")
            return False
            
        fix_type = suggested_fix.get("type", "command")
        
        if fix_type == "patch":
            target_file = suggested_fix.get("file", "unknown_file.py")
            patch_content = suggested_fix.get("content", "")
            print(colored(f"\n[SUGGESTION] The LLM suggests applying a code patch to `{target_file}`.", "yellow", attrs=["bold"]))
            print(colored(f"New file preview:\n{patch_content[:500]}...\n", "light_grey"))
            
            user_input = input(colored("Apply this code patch? (Y/N): ", "cyan", attrs=["bold"])).strip().lower()
            if user_input == 'y':
                from tools import Toolbelt
                success = Toolbelt.write_file(target_file, patch_content)
                if success:
                    print(colored(f"[OK] Patched `{target_file}` successfully.", "green", attrs=["bold"]))
                    print(colored(f"\n[RERUN] Rerunning original command: {command}...", "magenta", attrs=["bold"]))
                    self.log_history(command, "Healed (Patch)", error_msg, f"Patched {target_file}")
                    return self.run_command_with_healing(command)
                else:
                    print(colored("\n[WARN] Failed to write the patch to disk.", "light_yellow", attrs=["bold"]))
                    self.log_history(command, "Failed to apply fix", error_msg, "Disk write error")
                    return False
            else:
                print(colored("\n[ABORT] Fix rejected by user. Aborting healing process.", "red", attrs=["bold"]))
                self.log_history(command, "Rejected by User", error_msg, "Patch rejected")
                return False
                
        else: # Regular terminal command
            fix_command = suggested_fix.get("content", "")
            print(colored(f"\n[SUGGESTION] Suggested Terminal Fix:\n>> {fix_command}\n", "yellow", attrs=["bold"]))
            
            user_input = input(colored("Apply this fix? (Y/N): ", "cyan", attrs=["bold"])).strip().lower()
            if user_input == 'y':
                apply_success = self.applier.apply(fix_command)
                if apply_success:
                    print(colored(f"\n[RERUN] Rerunning original command: {command}...", "magenta", attrs=["bold"]))
                    self.log_history(command, "Healed (Command)", error_msg, fix_command)
                    return self.run_command_with_healing(command)
                else:
                    print(colored("\n[WARN] Could not apply fix automatically. Manual intervention required.", "light_yellow", attrs=["bold"]))
                    self.log_history(command, "Failed to apply fix", error_msg, fix_command)
                    return False
            else:
                print(colored("\n[ABORT] Fix rejected by user. Aborting healing process.", "red", attrs=["bold"]))
                self.log_history(command, "Rejected by User", error_msg, fix_command)
                return False
