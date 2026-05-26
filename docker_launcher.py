import os
import docker
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

def launch_container(task_id: str):
    try:
        client = docker.from_env()

        current_dir = Path(__file__).parent.resolve()
        credentials_name = "twinserviceAccountKey.json"
        credentials_path = current_dir / credentials_name

        container = client.containers.run(
            image="twin-worker-image:latest",
            command=f"python new_worker.py --task_id {task_id}",
            environment={
                "GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY"),
                "GROQ_API_KEY": os.environ.get("GROQ_API_KEY") 
            },
            volumes={
                str(current_dir): {
                    "bind": "/app",
                    "mode": "rw"
                },
                str(credentials_path): {
                    "bind": f"/app/{credentials_name}",
                    "mode": "ro"
                }
            },
            working_dir="/app",
            detach=True,
            auto_remove=True
        )

        print(f"Docker container started: {container.id}")
        return True

    except Exception as e:
        print(f"Docker Launch Failed: {str(e)}")
        return False