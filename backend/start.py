"""
Start the backend server.
Run from the project ROOT directory:
    backend\\.venv\\Scripts\\python backend/start.py
"""
import os
import sys

# Ensure we run from project root so 'backend' package is importable
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root)
sys.path.insert(0, root)

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=["backend"],
        reload_excludes=["backend/.venv", "backend/__pycache__", "*.pyc"],
    )
