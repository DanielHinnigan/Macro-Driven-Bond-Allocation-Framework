import psycopg2

# This is our "phone line" to the database
conn = psycopg2.connect(
    host="localhost",
    port="5433",
    database="postgres",  # The default database name
    user="postgres",      # The default admin user
    password="mysecretpassword"
)

# A "cursor" is our hand that reaches into the database to do stuff
cur = conn.cursor()

# Let's ask the database what time it thinks it is
cur.execute("SELECT NOW();")
result = cur.fetchone()

print(f"Database is alive! The time is: {result[0]}")

# Always close the connection
cur.close()
conn.close()