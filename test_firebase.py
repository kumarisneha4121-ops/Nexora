from firebase_service import create_task_document, get_task_document

task = create_task_document(
    task_id="task_001",
    command="open reddit",
    description="test firebase storage",
    source="chat"
)

print("Created task:")
print(task)

saved_task = get_task_document("task_001")

print("Read back from Firebase:")
print(saved_task)