from datetime import datetime, timezone
import os
import re

import certifi
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

load_dotenv()

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def get_users_collection():
    """Return the configured MongoDB users collection."""
    mongo_uri = os.environ.get("MONGO_URI")
    if not mongo_uri:
        raise RuntimeError("MONGO_URI environment variable is not set.")

    db_name = os.environ.get("MONGO_DB", "authentication")
    collection_name = os.environ.get("MONGO_COLLECTION", "users")

    client = MongoClient(
        mongo_uri,
        tlsCAFile=certifi.where(),
        serverSelectionTimeoutMS=5000,
    )
    collection = client[db_name][collection_name]
    return collection


def create_app(users_collection=None):
    """Create and configure the Flask registration application."""
    app = Flask(__name__)
    app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-key")
    app.config["USERS_COLLECTION"] = users_collection

    def resolve_collection():
        if app.config["USERS_COLLECTION"] is not None:
            return app.config["USERS_COLLECTION"]
        collection = get_users_collection()
        app.config["USERS_COLLECTION"] = collection
        return collection

    @app.get("/")
    def index():
        return render_template("register.html", form_data={})

    @app.post("/register")
    def register():
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        address = request.form.get("address", "").strip()
        form_data = {"name": name, "email": email, "address": address}

        errors = []
        if not name:
            errors.append("Name is required.")
        if not email or not EMAIL_REGEX.match(email):
            errors.append("A valid email address is required.")
        if not address:
            errors.append("Address is required.")

        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("register.html", form_data=form_data), 400

        try:
            collection = resolve_collection()
            if collection.find_one({"email": email}):
                flash("An account with this email is already registered.", "error")
                return render_template("register.html", form_data=form_data), 409

            collection.insert_one(
                {
                    "name": name,
                    "email": email,
                    "address": address,
                    "created_at": datetime.now(timezone.utc),
                }
            )
        except DuplicateKeyError:
            flash("An account with this email is already registered.", "error")
            return render_template("register.html", form_data=form_data), 409
        except PyMongoError as exc:
            flash(f"Database error: {exc}", "error")
            return render_template("register.html", form_data=form_data), 500

        flash("Registration successful!", "success")
        return redirect(url_for("index"))

    return app


# Module-level app for WSGI hosts such as Vercel.
app = create_app()


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
