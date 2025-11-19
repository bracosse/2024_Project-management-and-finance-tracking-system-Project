import sqlite3

def update_db():
    conn = sqlite3.connect('projects.db')
    c = conn.cursor()

    # Add invoice_id column to income table
    try:
      c.execute("ALTER TABLE income ADD COLUMN invoice_id TEXT")
    except sqlite3.OperationalError as e:
         print("Column probably already exists: ", e)

    # Add invoice_id column to expenses table
    try:
       c.execute("ALTER TABLE expenses ADD COLUMN invoice_id TEXT")
    except sqlite3.OperationalError as e:
        print("Column probably already exists: ", e)

    conn.commit()
    conn.close()

if __name__ == '__main__':
    update_db()
    print("Database updated successfully!")