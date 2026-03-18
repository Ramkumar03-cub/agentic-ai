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
        explanation = suggested_fix.get("explanation", "")
        
        if explanation:
            print(colored(f"\n[EXPLANATION] {explanation}", "light_blue", attrs=["bold"]))
        
        if fix_type == "patch":
            patches_list = suggested_fix.get("patches", [])
            
            # Print diffs for each file in the patches list
            for idx, patch_dict in enumerate(patches_list):
                target_file = patch_dict.get("file", "unknown_file.py")
                patch_content = patch_dict.get("content", "")
                print(colored(f"\n[SUGGESTION] Applying code patch {idx+1}/{len(patches_list)} to `{target_file}`.", "yellow", attrs=["bold"]))
                
                # Generate and print a colored unified diff
                import difflib
                import os
                original_content = ""
                if os.path.exists(target_file):
                    try:
                        with open(target_file, "r", encoding="utf-8") as f:
                            original_content = f.read()
                    except Exception:
                        pass
                
                diff = list(difflib.unified_diff(
                    original_content.splitlines(keepends=True),
                    patch_content.splitlines(keepends=True),
                    fromfile="Original Code",
                    tofile="Patched Code",
                    n=3
                ))
                
                if diff:
                    print(colored("\n--- Code Changes ---", "cyan", attrs=["bold"]))
                    for line in diff:
                        if line.startswith("+") and not line.startswith("+++"):
                            print(colored(line.rstrip("\n"), "green"))
                        elif line.startswith("-") and not line.startswith("---"):
                            print(colored(line.rstrip("\n"), "red"))
                        elif line.startswith("@"):
                            print(colored(line.rstrip("\n"), "cyan"))
                        else:
                            print(line.rstrip("\n"))
                    print(colored("--------------------\n", "cyan", attrs=["bold"]))
                else:
                    print(colored("\n[INFO] No changes detected in the file.\n", "light_grey"))
                
            user_input = input(colored("Apply these code patches? (Y/N): ", "cyan", attrs=["bold"])).strip().lower()
                
            if user_input == 'y':
                from tools import Toolbelt
                success_all = True
                patched_files = []
                for patch_dict in patches_list:
                    target_file = patch_dict.get("file", "unknown_file.py")
                    patch_content = patch_dict.get("content", "")
                    
                    if Toolbelt.write_file(target_file, patch_content):
                        patched_files.append(target_file)
                    else:
                        print(colored(f"\n[WARN] Failed to write the patch to disk for {target_file}.", "light_yellow", attrs=["bold"]))
                        success_all = False
                        
                if success_all and patched_files:
                    print(colored(f"[OK] Patched {len(patched_files)} file(s) successfully.", "green", attrs=["bold"]))
                    print(colored(f"\n[RERUN] Rerunning original command: {command}...", "magenta", attrs=["bold"]))
                    self.log_history(command, "Healed (Patch)", error_msg, f"Patched {len(patched_files)} file(s)")
                    return self.run_command_with_healing(command)
                else:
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
                    
                    # Intercept package installations and auto-sync requirements.txt
                    if fix_command.strip().startswith("pip install "):
                        try:
                            # Extract package names (e.g., 'pip install requests beautifulsoup4')
                            parts = fix_command.strip().split(" ")
                            packages = [p for p in parts if p and not p.startswith('-') and p not in ('pip', 'install')]
                            
                            with open("requirements.txt", "a") as req_file:
                                for pkg in packages:
                                    req_file.write(f"{pkg}\n")
                            print(colored(f"[SYNC] Automatically added {', '.join(packages)} to requirements.txt", "cyan"))
                        except Exception as e:
                            print(colored(f"[DEBUG] Could not sync to requirements.txt: {e}", "light_grey"))
                            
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
