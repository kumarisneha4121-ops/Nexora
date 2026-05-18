import os
import json
os.makedirs("C:/twin/tasks/task_999", exist_ok=True)
with open("C:/twin/tasks/task_999/task.json", "w") as f:
    json.dump({"command": "Find the top EV cars from Mahindra and Tata and give me a quick summary."}, f)


with open("C:/twin/tasks/task_999/status.json", "w") as f:
    json.dump({"status": "queued"}, f)

print(" Trigger successfully dropped into C:/twin/tasks/task_999!")