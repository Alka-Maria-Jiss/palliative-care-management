import pymysql

try:
    connection = pymysql.connect(
        host='localhost',
        user='root',
        password='5655'
    )
    with connection.cursor() as cursor:
        cursor.execute("CREATE DATABASE IF NOT EXISTS palliative_serenity_db;")
    print("Database created successfully")
    connection.close()
except Exception as e:
    print(f"Error: {e}")
