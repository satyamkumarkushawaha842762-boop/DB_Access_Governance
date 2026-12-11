
from db import get_db_connection

connection = None

try:
    connection = get_db_connection()

    print("Successfully connected to MySQL database!")
    print("Database:", connection.database)

except Exception as error:
    print("Database connection failed:", error)

finally:
    if connection is not None and connection.is_connected():
        connection.close()
        print("MySQL connection closed.")
