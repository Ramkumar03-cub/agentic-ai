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
        print(f"\nRunning command: {command}")
        success, stdout, stderr = self.runner.run(command)
        
        if success:
            print("\n[OK] Command executed successfully!")
            if stdout.strip():
                print(stdout)
            self.log_history(command, "Success")
            return True
            
        print("\n[FAIL] Command failed! Detecting error...")
        error_msg = self.parser.parse(stderr, stdout)
        print(f"\n--- Error detected ---\n{error_msg}\n----------------------\n")
        
        print("[LLM] Analyzing error and generating fix...")
        try:
            suggested_fix = self.generator.generate_fix(command, error_msg)
            # Ensure we got a dictionary back
            if not isinstance(suggested_fix, dict):
                print("[ERROR] Internal error: LLM didn't return a structured dictionary.")
                self.log_history(command, "Error", error_msg, "Internal Error Parser")
                return False
        except Exception as e:
            print(f"Failed to query LLM for a fix: {e}")
            print("Ensure GROQ_API_KEY is properly set in the environment.")
            self.log_history(command, "Error", error_msg, "API/LLM Error")
            return False
            
        fix_type = suggested_fix.get("type", "command")
        
        if fix_type == "patch":
            target_file = suggested_fix.get("file", "unknown_file.py")
            patch_content = suggested_fix.get("content", "")
            print(f"\n[SUGGESTION] The LLM suggests applying a code patch to `{target_file}`.")
            print(f"New file preview:\n{patch_content[:500]}...\n")
            
            user_input = input("Apply this code patch? (Y/N): ").strip().lower()
            if user_input == 'y':
                from tools import Toolbelt
                success = Toolbelt.write_file(target_file, patch_content)
                if success:
                    print(f"[OK] Patched `{target_file}` successfully.")
                    print(f"\n[RERUN] Rerunning original command: {command}...")
                    self.log_history(command, "Healed (Patch)", error_msg, f"Patched {target_file}")
                    return self.run_command_with_healing(command)
                else:
                    print("\n[WARN] Failed to write the patch to disk.")
                    self.log_history(command, "Failed to apply fix", error_msg, "Disk write error")
                    return False
            else:
                print("\n[ABORT] Fix rejected by user. Aborting healing process.")
                self.log_history(command, "Rejected by User", error_msg, "Patch rejected")
                return False
                
        else: # Regular terminal command
            fix_command = suggested_fix.get("content", "")
            print(f"\n[SUGGESTION] Suggested Terminal Fix:\n>> {fix_command}\n")
            
            user_input = input("Apply this fix? (Y/N): ").strip().lower()
            if user_input == 'y':
                apply_success = self.applier.apply(fix_command)
                if apply_success:
                    print(f"\n[RERUN] Rerunning original command: {command}...")
                    self.log_history(command, "Healed (Command)", error_msg, fix_command)
                    return self.run_command_with_healing(command)
                else:
                    print("\n[WARN] Could not apply fix automatically. Manual intervention required.")
                    self.log_history(command, "Failed to apply fix", error_msg, fix_command)
                    return False
            else:
                print("\n[ABORT] Fix rejected by user. Aborting healing process.")
                self.log_history(command, "Rejected by User", error_msg, fix_command)
                return False
