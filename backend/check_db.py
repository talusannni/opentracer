import sqlite3

conn = sqlite3.connect('./security_test.db')
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print("Tables:", tables)

# Get schema for users table
for table in tables:
    if 'user' in table[0].lower():
        cursor.execute(f"PRAGMA table_info({table[0]})")
        columns = cursor.fetchall()
        print(f"\nSchema for {table[0]}:")
        for col in columns:
            print(col)
        
        # Get data
        cursor.execute(f"SELECT * FROM {table[0]}")
        rows = cursor.fetchall()
        print(f"\nData in {table[0]}:")
        for row in rows:
            print(row)

conn.close()
