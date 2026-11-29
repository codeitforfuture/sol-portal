import os
from app import create_app

env = os.getenv("FLASK_ENV", "production").lower()
if env not in ("development", "production", "testing"):
    env = "production"

app = create_app(env)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)