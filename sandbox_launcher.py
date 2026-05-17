import subprocess
import time
import os
import sys
from pathlib import Path

def is_sandbox_running():
    """Checks the Windows process list to see if Windows Sandbox is active."""
    try:
        import psutil
        for proc in psutil.process_iter(['name']):
            if proc.info['name'] and proc.info['name'].lower() == "windowssandbox.exe":
                return True
    except ImportError:
        # Fallback if psutil isn't installed using native tasklist command
        output = subprocess.check_output("tasklist", shell=True, text=True)
        if "WindowsSandbox.exe" in output:
            return True
    return False

def launch_sandbox_api(wsb_filename: str = "twinTask.wsb", timeout_seconds: int = 30):
    wsb_path = Path(wsb_filename).resolve()
    
    if not wsb_path.exists():
        print(f" Error: Could not find configuration file at '{wsb_path}'")
        print("Please run your file generation script first.")
        return False

    print(f"Triggering API call to launch: {wsb_path.name}...")
    
    try:
        
        os.startfile(str(wsb_path))
        
        print(" Waiting for Sandbox to register in Windows system virtualization...")
        
        # Poll the system to confirm it successfully boots up
        start_time = time.time()
        while time.time() - start_time < timeout_seconds:
            if is_sandbox_running():
                print("\n [SUCCESS] Windows Sandbox has successfully booted and is running active!")
                return True
            time.sleep(1.5)
            sys.stdout.write(".")
            sys.stdout.flush()
            
        print("\nTimeout: The process was triggered, but its window couldn't be detected in time.")
        return False

    except Exception as e:
        print(f"\n API Launch Failed: {str(e)}")
        return False

if __name__ == "__main__":
    # Ensure this runs in the directory containing your generated 'twinTask.wsb' file
    launch_sandbox_api("twinTask.wsb")