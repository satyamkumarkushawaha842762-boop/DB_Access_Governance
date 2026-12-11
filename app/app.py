
from flask import Flask, render_template, request, session, redirect, url_for, flash
import os
from pathlib import Path
from dotenv import load_dotenv
from werkzeug.security import check_password_hash
from db import get_db_connection

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")


# -------------------------
# ADMIN LOGIN
# -------------------------

@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            query = """
                SELECT admin_id, username, password_hash
                FROM admins
                WHERE username = %s
            """

            cursor.execute(query, (username,))
            admin = cursor.fetchone()

            if admin and check_password_hash(
                admin["password_hash"], password
            ):
                session.clear()
                session["admin_id"] = admin["admin_id"]
                session["admin_username"] = admin["username"]

                return redirect(url_for("dashboard"))

            return render_template(
                "login.html",
                error="Invalid username or password"
            ), 401

        except Exception:
            app.logger.exception("Admin login error")
            return "Something went wrong. Please try again.", 500

        finally:
            if cursor is not None:
                cursor.close()

            if connection is not None and connection.is_connected():
                connection.close()

    return render_template("login.html")


# -------------------------
# ADMIN DASHBOARD
# -------------------------

@app.route("/dashboard")
def dashboard():

    if "admin_id" not in session:
        return redirect(url_for("home"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                (SELECT COUNT(*) FROM users) AS total_users,
                (SELECT COUNT(*) FROM `databases`) AS total_databases,
                (SELECT COUNT(*) FROM access_requests
                 WHERE status = 'Pending') AS pending_requests,
                (SELECT COUNT(*) FROM access_grants
                 WHERE status = 'Active') AS active_grants
        """

        cursor.execute(query)
        stats = cursor.fetchone()

        return render_template(
            "dashboard.html",
            username=session["admin_username"],
            stats=stats
        )

    except Exception:
        app.logger.exception("Dashboard loading error")
        return "Dashboard could not be loaded.", 500

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()


# -------------------------
# ACCESS REQUESTS
# -------------------------

@app.route("/requests")
def requests_page():

    if "admin_id" not in session:
        return redirect(url_for("home"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT request_id, user_id, database_id,
                   reason, status, requested_at
            FROM access_requests
            ORDER BY request_id DESC
        """)

        requests_data = cursor.fetchall()

        print("REQUESTS DATA:", requests_data)

        return render_template(
            "requests.html",
            requests_data=requests_data
        )

    except Exception:
        app.logger.exception("Requests page loading error")
        return "Requests could not be loaded.", 500

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()


# -------------------------
# APPROVE ACCESS REQUEST
# -------------------------

@app.route("/approve/<int:request_id>", methods=["POST"])
def approve_request(request_id):

    if "admin_id" not in session:
        return redirect(url_for("home"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        connection.start_transaction()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT user_id, database_id, status
            FROM access_requests
            WHERE request_id = %s
            FOR UPDATE
        """, (request_id,))

        access_request = cursor.fetchone()

        if not access_request or access_request["status"] != "Pending":
            connection.rollback()
            flash("Request not found or already reviewed.")
            return redirect(url_for("requests_page"))

        admin_id = session["admin_id"]

        cursor.execute("""
            UPDATE access_requests
            SET status = 'Approved',
                reviewed_by = %s,
                reviewed_at = NOW()
            WHERE request_id = %s
        """, (admin_id, request_id))

        cursor.execute("""
            INSERT INTO access_grants
            (request_id, user_id, database_id, granted_by, status)
            VALUES (%s, %s, %s, %s, 'Active')
        """, (
            request_id,
            access_request["user_id"],
            access_request["database_id"],
            admin_id
        ))

        cursor.execute("""
            INSERT INTO audit_logs
            (admin_id, user_id, action, details)
            VALUES (%s, %s, 'Request Approved', %s)
        """, (
            admin_id,
            access_request["user_id"],
            f"Request ID {request_id} approved"
        ))

        connection.commit()
        flash("Request approved successfully.")

    except Exception:
        if connection is not None:
            connection.rollback()

        app.logger.exception("Approve request error")
        flash("Could not approve request.")

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()

    return redirect(url_for("requests_page"))


# -------------------------
# REJECT ACCESS REQUEST
# -------------------------

@app.route("/reject/<int:request_id>", methods=["POST"])
def reject_request(request_id):

    if "admin_id" not in session:
        return redirect(url_for("home"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        connection.start_transaction()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT user_id, status
            FROM access_requests
            WHERE request_id = %s
            FOR UPDATE
        """, (request_id,))

        access_request = cursor.fetchone()

        if not access_request or access_request["status"] != "Pending":
            connection.rollback()
            flash("Request not found or already reviewed.")
            return redirect(url_for("requests_page"))

        admin_id = session["admin_id"]

        cursor.execute("""
            UPDATE access_requests
            SET status = 'Rejected',
                reviewed_by = %s,
                reviewed_at = NOW()
            WHERE request_id = %s
        """, (admin_id, request_id))

        cursor.execute("""
            INSERT INTO audit_logs
            (admin_id, user_id, action, details)
            VALUES (%s, %s, 'Request Rejected', %s)
        """, (
            admin_id,
            access_request["user_id"],
            f"Request ID {request_id} rejected"
        ))

        connection.commit()
        flash("Request rejected successfully.")

    except Exception:
        if connection is not None:
            connection.rollback()

        app.logger.exception("Reject request error")
        flash("Could not reject request.")

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()

    return redirect(url_for("requests_page"))


# -------------------------
# AUDIT LOGS
# -------------------------

@app.route("/audit-logs")
def audit_logs():

    if "admin_id" not in session:
        return redirect(url_for("home"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT log_id, admin_id, user_id,
                   action, details, created_at
            FROM audit_logs
            ORDER BY log_id DESC
        """)

        logs = cursor.fetchall()

        return render_template(
            "audit_logs.html",
            logs=logs
        )

    except Exception:
        app.logger.exception("Audit logs page loading error")
        return "Audit logs could not be loaded.", 500

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()


# -------------------------
# LOGOUT
# -------------------------

@app.route("/logout")
def logout():

    session.clear()
    return redirect(url_for("home"))


# -------------------------
# RUN APPLICATION
# -------------------------

if __name__ == "__main__":
    app.run(debug=True)
