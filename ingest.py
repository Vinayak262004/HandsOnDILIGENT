import sqlite3
import csv
import os
conn = sqlite3.connect('ecommerce.db')
cursor = conn.cursor()
filenames = ['customers.csv', 'categories.csv', 'products.csv', 'orders.csv', 'order_items.csv']
for filename in filenames:
    if not os.path.exists(filename):
        print(f"Warning: {filename} not found, skipping...")
        continue
    
    print(f"Processing {filename}...")
    with open(filename, 'r', encoding='utf-8') as file:
        reader = csv.reader(file)
        header = next(reader) 
        table_name = filename.replace('.csv', '')
        create_columns = []
        for col in header:
            col_clean = col.strip()
            create_columns.append(f"{col_clean} TEXT")
        
        create_table_sql = f"CREATE TABLE IF NOT EXISTS {table_name} ({', '.join(create_columns)})"
        
        cursor.execute(f"DROP TABLE IF EXISTS {table_name}")
        cursor.execute(create_table_sql)
        placeholders = ', '.join(['?' for _ in header])
        insert_sql = f"INSERT INTO {table_name} ({', '.join(header)}) VALUES ({placeholders})"
        valid_rows = []
        for row in reader:
            if row and any(cell.strip() for cell in row): 
                while len(row) < len(header):
                    row.append('')
                row = row[:len(header)]
                valid_rows.append(row)
        if valid_rows:
            cursor.executemany(insert_sql, valid_rows)
            print(f"  Inserted {len(valid_rows)} rows into {table_name}")
        else:
            print(f"  No valid rows found in {filename}")


conn.commit()

print("\nDatabase creation complete!")
print("\nTables created:")
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
for table in tables:
    table_name = table[0]
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = cursor.fetchone()[0]
    print(f"  {table_name}: {count} rows")

conn.close()

import sqlite3
import csv
import os
conn = sqlite3.connect('ecommerce.db')
cursor = conn.cursor()
filenames = ['customers.csv', 'categories.csv', 'products.csv', 'orders.csv', 'order_items.csv']
for filename in filenames:
    if not os.path.exists(filename):
        print(f"Warning: {filename} not found, skipping...")
        continue
    
    print(f"Processing {filename}...")
    with open(filename, 'r', encoding='utf-8') as file:
        reader = csv.reader(file)
        header = next(reader) 
        table_name = filename.replace('.csv', '')
        create_columns = []
        for col in header:
            col_clean = col.strip()
            create_columns.append(f"{col_clean} TEXT")
        
        create_table_sql = f"CREATE TABLE IF NOT EXISTS {table_name} ({', '.join(create_columns)})"
        
        cursor.execute(f"DROP TABLE IF EXISTS {table_name}")
        cursor.execute(create_table_sql)
        placeholders = ', '.join(['?' for _ in header])
        insert_sql = f"INSERT INTO {table_name} ({', '.join(header)}) VALUES ({placeholders})"
        valid_rows = []
        for row in reader:
            if row and any(cell.strip() for cell in row): 
                while len(row) < len(header):
                    row.append('')
                row = row[:len(header)]
                valid_rows.append(row)
        if valid_rows:
            cursor.executemany(insert_sql, valid_rows)
            print(f"  Inserted {len(valid_rows)} rows into {table_name}")
        else:
            print(f"  No valid rows found in {filename}")


conn.commit()

print("\nDatabase creation complete!")
print("\nTables created:")
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
for table in tables:
    table_name = table[0]
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = cursor.fetchone()[0]
    print(f"  {table_name}: {count} rows")

conn.close()

