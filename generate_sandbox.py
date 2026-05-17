import os
from pathlib import Path

def generate_sandbox_config(output_path: str = "twinTask.wsb"):
    # Define paths
    host_folder = r"C:\twin\tasks"
    sandbox_folder = r"C:\Users\WDAGUtilityAccount\Desktop\tasks"
    
    # Ensure the host directory exists before generating the file
    os.makedirs(host_folder, exist_ok=True)
    
    # Constructing the WSB XML string
    # We set ReadOnly to false so the Sandbox worker can update task statuses
    wsb_content = f"""<Configuration>
    <VGpu>Enable</VGpu>
    <Networking>Enable</Networking>
    <MappedFolders>
        <MappedFolder>
            <HostFolder>{host_folder}</HostFolder>
            <SandboxFolder>{sandbox_folder}</SandboxFolder>
            <ReadOnly>false</ReadOnly>
        </MappedFolder>
    </MappedFolders>
    <ClipboardRedirection>Enable</ClipboardRedirection>
    <MemoryInMB>4096</MemoryInMB>
</Configuration>"""

    # Write the configuration to file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(wsb_content.strip())
        
    print(f" Successfully generated Windows Sandbox file at: {Path(output_path).resolve()}")
    print(f" Shared folder mapped: {host_folder} ──► Sandbox Desktop\\tasks")

if __name__ == "__main__":
    # Generate the twinTask.wsb file in the current working directory
    generate_sandbox_config()