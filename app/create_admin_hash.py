
from getpass import getpass
from werkzeug.security import generate_password_hash
from db import get_db_connection

password = getpass("Create a new admin password (12+ characters): ")
confirm_password = getpass("Confirm new admin password: ")

if len(password) < 12:
    print("Password must be at least 12 characters long.")

elif password != confirm_password:
    print("Passwords do not match.")

else:
    connection = None
    cursor = None

    try:
        password_hash = generate_password_hash(password)

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "UPDATE admins SET password_hash = %s WHERE username = %s",
            (password_hash, "admin1")
        )

        connection.commit()

        if cursor.rowcount == 1:
            print("Admin password hash updated successfully!")
        else:
            connection.rollback()
            print("Admin account admin1 was not found.")

    except Exception as error:
        if connection is not None:
            connection.rollback()

        print("Password update failed:", error)

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()
