from pathlib import Path
from flask import Flask, jsonify,request
from config import CONFIG_MAP
from extensions import db, jwt, cors

def create_app(config_name: str = "default") -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(CONFIG_MAP.get(config_name, CONFIG_MAP["default"]))
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config["ALLOWED_ORIGINS"]}}, supports_credentials=False)

    from auth import bp as auth_bp
    from admin import bp as admin_bp
    from faculty_api import bp as faculty_bp
    from principal import bp as principal_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(faculty_bp, url_prefix="/api/faculty")
    app.register_blueprint(principal_bp, url_prefix="/api/principal")

    @app.route("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "sol-portal-api"})

    @app.errorhandler(404)
    def not_found(_): return jsonify({"error": "Not found"}), 404

    @app.errorhandler(500)
    def server_error(_): return jsonify({"error": "Internal server error"}), 500

# ... (existing code in app.py) ...

    @app.errorhandler(500)
    def server_error(_):
        return jsonify({"error": "Internal server error"}), 500

    # --- TEMPORARY ROUTE TO SEED THE DATABASE ON RENDER ---
    @app.route("/api/admin/seed-database", methods=["GET"])
    def run_seed():
        # This is a simple security check to prevent unauthorized access.
        # You can use any secret string you like.
        secret = request.args.get('secret')
        if secret != 'sol-seed-2026':
            return jsonify({"error": "Unauthorized"}), 401
        
        from seed import seed_database
        try:
            seed_database()
            return jsonify({"message": "Database seeded successfully!"}), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    with app.app_context():
        db.create_all()

    return app

    with app.app_context():
        db.create_all()

    return app

if __name__ == "__main__":
    app = create_app("development")
    app.run(host="127.0.0.1", port=5000, debug=True)