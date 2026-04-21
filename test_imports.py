"""Quick import test — run with: backend/.venv/Scripts/python test_imports.py"""
import sys
sys.path.insert(0, ".")

errors = []

modules = [
    "backend.config",
    "backend.db.database",
    "backend.db.models",
    "backend.zoho.client",
    "backend.memory.short_term",
    "backend.memory.long_term",
    "backend.auth.middleware",
    "backend.auth.zoho_oauth",
    "backend.agents.tools",
    "backend.agents.query_agent",
    "backend.agents.action_agent",
    "backend.agents.graph",
    "backend.agents.supervisor",
    "backend.routers.auth",
    "backend.routers.chat",
    "backend.main",
]

for mod in modules:
    try:
        __import__(mod)
        print(f"  OK  {mod}")
    except Exception as e:
        print(f"  FAIL {mod}: {e}")
        errors.append(mod)

print()
if errors:
    print(f"FAILED: {errors}")
    sys.exit(1)
else:
    from backend.main import app
    routes = [r.path for r in app.routes]
    print(f"ALL OK — {len(routes)} routes: {routes}")
