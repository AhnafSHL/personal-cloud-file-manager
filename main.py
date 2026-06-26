from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
import os
from urllib.parse import unquote

app = FastAPI()

# 🗄️ Explicitly list the drives you want to allow access to
ALLOWED_DRIVES = ["C:\\", "D:\\", "E:\\"]

@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    try:
        with open("index.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="index.html file missing")

@app.get("/api/files")
def list_files(path: str = ""):
    # 1. Home Screen: If no path is specified, show the available drives
    if not path or path.strip() == "":
        items = []
        for drive in ALLOWED_DRIVES:
            if os.path.exists(drive):
                items.append({
                    "name": f"Local Disk ({drive[0].upper()}:)",
                    "is_dir": True,
                    "rel_path": drive.replace("\\", "/") # Normalize slashes for web
                })
        return {"current_path": "My Computer", "items": items}

    # 2. Deeper Navigation
    decoded_path = unquote(path)
    target_path = os.path.abspath(decoded_path)

    # 🔒 Security Check: Ensure the target path resides inside one of the allowed drives
    is_valid = any(target_path.startswith(os.path.abspath(drive)) for drive in ALLOWED_DRIVES)
    if not is_valid:
        raise HTTPException(status_code=403, detail="Access Denied: Sandbox escape prevented")

    if not os.path.exists(target_path):
        raise HTTPException(status_code=404, detail="Path not found")

    try:
        items = []
        for item in os.listdir(target_path):
            full_item_path = os.path.join(target_path, item)
            try:
                # Filter out system files or hidden items that cause Permission Errors in Windows
                is_directory = os.path.isdir(full_item_path)
                items.append({
                    "name": item,
                    "is_dir": is_directory,
                    "rel_path": full_item_path.replace("\\", "/")
                })
            except PermissionError:
                continue # Gracefully skip system folders like "System Volume Information"
        
        # Sort folders first, then files alphabetically
        items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
        return {"current_path": decoded_path, "items": items}
        
    except PermissionError:
        raise HTTPException(status_code=403, detail="Permission Denied for this folder")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/download")
def download_file(path: str = ""):
    decoded_path = unquote(path)
    target_path = os.path.abspath(decoded_path)

    # 🔒 Security Check
    is_valid = any(target_path.startswith(os.path.abspath(drive)) for drive in ALLOWED_DRIVES)
    if not is_valid:
        raise HTTPException(status_code=403, detail="Access Denied")

    if not os.path.exists(target_path) or os.path.isdir(target_path):
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(target_path)