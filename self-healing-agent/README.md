# Self-Healing Developer Agent

## Project Overview
An AI-powered developer assistant that monitors command execution, detects errors (like Python tracebacks), analyzes the problem using an LLM, and suggests or applies fixes automatically after user approval. 

## Features
- **Observe**: Runs developers' CLI commands and captures output/errors.
- **Reason**: Extracts error logs and sends them to a LangChain Groq agent to analyze the problem and generate fixes.
- **Act**: Suggests a shell command to fix the issue and can automatically apply it with user approval.
- **Verify**: Reruns the original command to ensure the fix was successful.

## Architecture
The system contains the following modular components:
- `main.py`: CLI Entrypoint interface.
- `agent.py`: Main orchestrator connecting all modules (Agent Controller).
- `command_runner.py`: Executes developer commands and captures stdout/stderr.
- `error_parser.py`: Extracts and normalizes errors.
- `fix_generator.py`: LLM Reasoning Engine using `langchain-groq` and `llama-3.1-8b-instant`.
- `fix_applier.py`: Applies the proposed fix commands via subprocess.
- `tools.py`: Utility functions and helper tools.

## Installation Steps
1. Navigate to the project directory.
2. Ensure you have Python installed.
3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create a `.env` file in the root directory and add your Groq API key (get one free at [console.groq.com](https://console.groq.com/keys)):
   ```
   GROQ_API_KEY=your_actual_api_key_here
   ```

## How to Run
You can run a command directly via arguments:
```bash
python main.py python app.py
```

Or you can start the interactive loop:
```bash
python main.py
```
Inside the interactive loop, type commands.

## Example Output
```text
Enter a command to run (or 'exit' to quit): python app.py

Running command: python app.py

❌ Command failed! Detecting error...

--- Error detected ---
Traceback (most recent call last):
  File "app.py", line 1, in <module>
    import pandas
ModuleNotFoundError: No module named 'pandas'
----------------------

🤖 Analyzing error and generating fix...

💡 Suggested Fix:
>> pip install pandas

Apply this fix? (Y/N): y

[FixApplier] Applying fix: pip install pandas
[FixApplier] Fix applied successfully.

🔄 Rerunning original command: python app.py...

✅ Command executed successfully!
```

## Future Improvements
- **Error Memory Database**: Store past fixes in a local DB so identical errors are instantly resolved.
- **Automated Code Patching**: Edit files directly for logical bugs instead of just running terminal commands.
- **Streamlit Dashboard**: A nice web UI visualization for logs and interventions.
- **Auto Git Commits**: Commit patches automatically when they rescue the execution!
