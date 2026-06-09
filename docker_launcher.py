import subprocess
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

def launch_container(task_id: str):
    """
    Previously launched a Docker container. Now it launches a local Python subprocess 
    so the visible browser window can pop up on the user's actual screen.
    """
    try:
        current_dir = Path(__file__).parent.resolve()
        
        process = subprocess.Popen(
            ["python", "new_worker.py", "--task_id", task_id],
            cwd=str(current_dir),
            env=os.environ.copy(),
            shell=True 
        )

        print(f" Local Worker successfully started for task {task_id} (PID: {process.pid})")
        return True

    except Exception as e:
        print(f" Local Launch Failed: {str(e)}")
        return False