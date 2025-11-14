import sqlite3

# Define table relationships (foreign keys)
TABLE_RELATIONSHIPS = {
    'orders': {'customer_id': 'customers.customer_id'},
    'order_items': {
        'order_id': 'orders.order_id',
        'product_id': 'products.product_id'
    },
    'products': {'category_id': 'categories.category_id'},
    'categories': {'parent_category_id': 'categories.category_id'}  # self-referencing
}

def get_tables(cursor):
    """Get all table names from the database."""
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    return [row[0] for row in cursor.fetchall()]

def get_columns(cursor, table_name):
    """Get all column names for a given table."""
    cursor.execute(f"PRAGMA table_info({table_name})")
    return [row[1] for row in cursor.fetchall()]

def find_join_condition(table1, table2):
    """Find the JOIN condition between two tables based on foreign keys."""
    # Check if table1 has a foreign key to table2
    if table1 in TABLE_RELATIONSHIPS:
        for fk_col, ref in TABLE_RELATIONSHIPS[table1].items():
            ref_table, ref_col = ref.split('.')
            if ref_table == table2:
                return f"{table1}.{fk_col} = {table2}.{ref_col}"
    
    # Check if table2 has a foreign key to table1
    if table2 in TABLE_RELATIONSHIPS:
        for fk_col, ref in TABLE_RELATIONSHIPS[table2].items():
            ref_table, ref_col = ref.split('.')
            if ref_table == table1:
                return f"{table1}.{ref_col} = {table2}.{fk_col}"
    
    return None

def build_join_path(selected_tables):
    """Build a path of JOINs connecting all selected tables."""
    if len(selected_tables) < 2:
        return []
    
    joins = []
    used_tables = [selected_tables[0]]
    remaining_tables = selected_tables[1:].copy()
    
    # Try to connect each remaining table to the used tables
    max_iterations = len(selected_tables) * len(selected_tables)
    iterations = 0
    
    while remaining_tables and iterations < max_iterations:
        iterations += 1
        found = False
        
        for table in remaining_tables[:]:  # Use slice to avoid modification during iteration
            for used_table in used_tables:
                join_condition = find_join_condition(table, used_table)
                if join_condition:
                    joins.append((table, used_table, join_condition))
                    used_tables.append(table)
                    remaining_tables.remove(table)
                    found = True
                    break
            if found:
                break
        
        if not found and remaining_tables:
            # Try reverse direction
            for table in remaining_tables[:]:
                for used_table in used_tables:
                    join_condition = find_join_condition(used_table, table)
                    if join_condition:
                        joins.append((table, used_table, join_condition))
                        used_tables.append(table)
                        remaining_tables.remove(table)
                        found = True
                        break
                if found:
                    break
        
        if not found:
            break
    
    return joins

def select_tables(cursor):
    """Let user select which tables to join."""
    tables = get_tables(cursor)
    
    print("\n--- Available Tables ---")
    for i, table in enumerate(tables, 1):
        print(f"{i}. {table}")
    
    print("\nSelect tables to join (enter numbers separated by commas, e.g., 1,2,3):")
    print("At least 2 tables are required for a JOIN.")
    
    while True:
        try:
            choices = input("Your selection: ").strip().split(',')
            selected_indices = [int(c.strip()) - 1 for c in choices if c.strip()]
            selected_tables = [tables[i] for i in selected_indices if 0 <= i < len(tables)]
            
            if len(selected_tables) < 1:
                print("Please select at least 1 table.")
                continue
            elif len(selected_tables) == 1:
                print(f"\nSelected table: {selected_tables[0]}")
                return selected_tables
            else:
                print(f"\nSelected tables: {', '.join(selected_tables)}")
                return selected_tables
        except ValueError:
            print("Invalid input. Please enter numbers separated by commas.")
        except IndexError:
            print("Invalid selection. Please try again.")

def select_columns(cursor, selected_tables):
    """Let user select which columns to display."""
    all_columns = {}
    
    print("\n--- Available Columns ---")
    col_index = 1
    column_map = {}  # Maps index to (table, column)
    
    for table in selected_tables:
        columns = get_columns(cursor, table)
        all_columns[table] = columns
        print(f"\n{table.upper()}:")
        for col in columns:
            print(f"  {col_index}. {table}.{col}")
            column_map[col_index] = (table, col)
            col_index += 1
    
    print("\nSelect columns to display (enter numbers separated by commas):")
    
    while True:
        try:
            choices = input("Your selection: ").strip().split(',')
            selected_indices = [int(c.strip()) for c in choices if c.strip()]
            selected_columns = []
            
            for idx in selected_indices:
                if idx in column_map:
                    table, col = column_map[idx]
                    selected_columns.append((table, col))
                else:
                    print(f"Warning: Index {idx} is invalid, skipping...")
            
            if not selected_columns:
                print("Please select at least one column.")
                continue
            
            print(f"\nSelected columns: {', '.join([f'{t}.{c}' for t, c in selected_columns])}")
            return selected_columns
        except ValueError:
            print("Invalid input. Please enter numbers separated by commas.")

def build_query(selected_tables, selected_columns):
    """Build the SQL query based on selected tables and columns."""
    # Create table aliases (use first letter, or first few letters if needed)
    table_aliases = {}
    used_aliases = set()
    for table in selected_tables:
        alias = table[0]
        counter = 1
        while alias in used_aliases:
            alias = table[:min(counter+1, len(table))]
            counter += 1
        table_aliases[table] = alias
        used_aliases.add(alias)
    
    # Build SELECT clause
    select_parts = []
    for table, col in selected_columns:
        alias = table_aliases[table]
        select_parts.append(f"{alias}.{col} AS {table}_{col}")
    
    select_clause = "SELECT " + ", ".join(select_parts)
    
    # Build FROM and JOIN clauses
    if len(selected_tables) == 1:
        table = selected_tables[0]
        alias = table_aliases[table]
        from_clause = f"FROM {table} {alias}"
        return f"{select_clause}\n{from_clause}"
    
    # Use first table as base
    base_table = selected_tables[0]
    base_alias = table_aliases[base_table]
    from_clause = f"FROM {base_table} {base_alias}"
    
    # Build JOINs
    joins = build_join_path(selected_tables)
    join_clauses = []
    
    for join_table, ref_table, condition in joins:
        join_alias = table_aliases[join_table]
        ref_alias = table_aliases[ref_table]
        # Replace table names with aliases in condition
        condition_with_aliases = condition.replace(f"{join_table}.", f"{join_alias}.").replace(f"{ref_table}.", f"{ref_alias}.")
        join_clauses.append(f"INNER JOIN {join_table} {join_alias} ON {condition_with_aliases}")
    
    # If we couldn't build all joins automatically, warn user
    if len(joins) < len(selected_tables) - 1:
        print("\nWarning: Could not automatically determine all JOIN conditions.")
        print("The query may not work correctly. Please verify table relationships.")
    
    query = f"{select_clause}\n{from_clause}\n" + "\n".join(join_clauses)
    return query

def execute_query(cursor, query, selected_columns):
    """Execute the query and display results."""
    try:
        cursor.execute(query)
        results = cursor.fetchall()
        
        if not results:
            print("\nNo results found.")
            return
        
        # Display results
        print("\n" + "=" * 80)
        print("QUERY RESULTS")
        print("=" * 80)
        
        # Print column headers
        headers = [f"{t}_{c}" for t, c in selected_columns]
        col_widths = [max(len(str(h)), 15) for h in headers]
        
        # Print header row
        header_row = " | ".join([h.ljust(col_widths[i]) for i, h in enumerate(headers)])
        print(header_row)
        print("-" * len(header_row))
        
        # Print data rows
        for row in results:
            row_str = " | ".join([str(val).ljust(col_widths[i]) if val is not None else "NULL".ljust(col_widths[i]) 
                                 for i, val in enumerate(row)])
            print(row_str)
        
        print("=" * 80)
        print(f"Total rows: {len(results)}")
        
        # Show the actual query
        print("\n--- Executed Query ---")
        print(query)
        
    except sqlite3.OperationalError as e:
        print(f"\nError executing query: {e}")
        print("\n--- Query that failed ---")
        print(query)

def custom_query_builder(cursor):
    """Main function for building custom queries."""
    print("\n" + "=" * 80)
    print("CUSTOM QUERY BUILDER")
    print("=" * 80)
    
    # Step 1: Select tables
    selected_tables = select_tables(cursor)
    
    # Step 2: Select columns
    selected_columns = select_columns(cursor, selected_tables)
    
    # Step 3: Build query
    query = build_query(selected_tables, selected_columns)
    
    # Step 4: Confirm and execute
    print("\n" + "=" * 80)
    print("BUILT QUERY")
    print("=" * 80)
    print(query)
    print("=" * 80)
    
    confirm = input("\nExecute this query? (y/n): ").strip().lower()
    if confirm == 'y':
        execute_query(cursor, query, selected_columns)
    else:
        print("Query cancelled.")

def print_menu():
    """Print the main menu."""
    print("\n" + "=" * 80)
    print("E-COMMERCE DATABASE QUERY BUILDER")
    print("=" * 80)
    print("1. Build Custom Query (Select Tables & Columns)")
    print("2. Quick Query: Total Spending per Customer")
    print("3. Quick Query: Products by Category")
    print("4. Quick Query: Orders by Customer")
    print("5. Exit")
    print("=" * 80)

def query_total_spending(cursor):
    """Quick query: Total spending per customer."""
    query = """
    SELECT 
        c.first_name || ' ' || c.last_name AS customer_name,
        ROUND(SUM(oi.subtotal), 2) AS total_spending
    FROM 
        customers c
        INNER JOIN orders o ON c.customer_id = o.customer_id
        INNER JOIN order_items oi ON o.order_id = oi.order_id
    GROUP BY 
        c.customer_id, c.first_name, c.last_name
    ORDER BY 
        total_spending DESC
    """
    
    try:
        cursor.execute(query)
        results = cursor.fetchall()
        
        print("\n--- Customer Spending Report ---")
        print("=" * 50)
        print(f"{'Customer Name':<30} {'Total Spending':>15}")
        print("-" * 50)
        
        for row in results:
            customer_name = row[0]
            total_spending = row[1]
            print(f"{customer_name:<30} ${total_spending:>14,.2f}")
        
        print("=" * 50)
        print(f"Total customers: {len(results)}\n")
    except sqlite3.OperationalError as e:
        print(f"Error: {e}")

def query_products_by_category(cursor):
    """Quick query: Products by category."""
    query = """
    SELECT 
        p.name AS product_name, 
        c.category_name
    FROM 
        products p
        INNER JOIN categories c ON p.category_id = c.category_id
    ORDER BY 
        c.category_name, p.name
    """
    
    try:
        cursor.execute(query)
        results = cursor.fetchall()
        
        print("\n--- Products by Category ---")
        print("=" * 60)
        print(f"{'Product Name':<40} {'Category':<20}")
        print("-" * 60)
        
        for row in results:
            print(f"{row[0]:<40} {row[1]:<20}")
        
        print("=" * 60)
        print(f"Total products: {len(results)}\n")
    except sqlite3.OperationalError as e:
        print(f"Error: {e}")

def query_orders_by_customer(cursor):
    """Quick query: Orders by customer."""
    query = """
    SELECT 
        c.first_name || ' ' || c.last_name AS customer_name,
        o.order_id,
        o.order_date
    FROM 
        customers c
        INNER JOIN orders o ON c.customer_id = o.customer_id
    ORDER BY 
        customer_name, o.order_date DESC
    """
    
    try:
        cursor.execute(query)
        results = cursor.fetchall()
        
        print("\n--- Orders by Customer ---")
        print("=" * 60)
        print(f"{'Customer Name':<30} {'Order ID':<15} {'Order Date':<15}")
        print("-" * 60)
        
        for row in results:
            print(f"{row[0]:<30} {row[1]:<15} {row[2]:<15}")
        
        print("=" * 60)
        print(f"Total orders listed: {len(results)}\n")
    except sqlite3.OperationalError as e:
        print(f"Error: {e}")

def main():
    """Main function."""
    try:
        conn = sqlite3.connect('ecommerce.db')
        cursor = conn.cursor()
    except sqlite3.Error as e:
        print(f"Error connecting to database: {e}")
        return
    
    while True:
        print_menu()
        choice = input("Enter your choice (1-5): ").strip()
        
        if choice == '1':
            custom_query_builder(cursor)
        elif choice == '2':
            query_total_spending(cursor)
        elif choice == '3':
            query_products_by_category(cursor)
        elif choice == '4':
            query_orders_by_customer(cursor)
        elif choice == '5':
            print("Exiting. Goodbye!")
            break
        else:
            print("Invalid choice. Please enter a number between 1 and 5.")
    
    conn.close()

if __name__ == "__main__":
    main()
