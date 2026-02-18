import mysql.connector
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from tabulate import tabulate

# ---------------- DATABASE CONNECTION ----------------
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root",
    database="restaurant_db"
)
cur = conn.cursor()

# ---------------- HELPER ----------------
def fmt(val):
    """Format decimal values to 2 places"""
    return f"{Decimal(val).quantize(Decimal('0.01'))}"

# ---------------- ADMIN FUNCTIONS ----------------
def add_menu():
    name = input("Enter item name: ")
    category = input("Enter category (Veg/Non-Veg/Starter/Biryani/Drink/Sweet): ")
    price = Decimal(input("Enter base price: "))
    cur.execute("INSERT INTO menu (item_name, category, price) VALUES (%s, %s, %s)", (name, category, price))
    conn.commit()
    print("✅ Item added successfully!\n")

def delete_menu():
    view_menu()
    item_id = input("Enter item ID to delete: ")
    cur.execute("DELETE FROM menu WHERE item_id=%s", (item_id,))
    conn.commit()
    print("✅ Item deleted successfully!\n")

def modify_menu():
    view_menu()
    item_id = input("Enter item ID to modify: ")
    new_price = Decimal(input("Enter new price: "))
    cur.execute("UPDATE menu SET price=%s WHERE item_id=%s", (new_price, item_id))
    conn.commit()
    print("✅ Item updated successfully!\n")

def view_menu():
    cur.execute("SELECT * FROM menu")
    rows = cur.fetchall()
    if not rows:
        print("⚠️ Menu is empty.\n")
        return []
    headers = ['Item ID', 'Item Name', 'Category', 'Price (₹)']
    print("\n------ MENU ------")
    print(tabulate(rows, headers=headers, tablefmt='grid'))
    print()
    return rows

def view_all_orders():
    cur.execute("SELECT * FROM orders")
    rows = cur.fetchall()
    if not rows:
        print("No orders found.\n")
        return
    headers = ['Order ID', 'User ID', 'Date', 'Total Amount (₹)']
    print("\n------ ALL ORDERS ------")
    print(tabulate(rows, headers=headers, tablefmt='grid'))
    print()

def view_user_bills():
    """Admin can view user details and their billing history"""
    cur.execute("""
        SELECT u.name, u.mobile, o.order_date, o.total_amount
        FROM users u
        JOIN orders o ON u.user_id = o.user_id
        ORDER BY o.order_date DESC;
    """)
    rows = cur.fetchall()
    if not rows:
        print("No user billing records found.\n")
        return
    headers = ['User Name', 'Mobile', 'Order Date', 'Bill Amount (₹)']
    print("\n------ USER BILL DETAILS ------")
    print(tabulate(rows, headers=headers, tablefmt='grid'))
    print()

def day_wise_profit():
    """Display profit for each day separately."""
    cur.execute("""
        SELECT order_date, SUM(total_amount)
        FROM orders
        GROUP BY order_date
        ORDER BY order_date;
    """)
    rows = cur.fetchall()
    if not rows:
        print("No profit data yet.\n")
        return

    report = []
    for order_date, total_collected in rows:
        total_collected = Decimal(total_collected)
        subtotal = (total_collected / Decimal('1.05')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        profit = (subtotal / Decimal('6')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        cost = (subtotal - profit).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        report.append([
            order_date.strftime('%Y-%m-%d'),
            fmt(total_collected),
            fmt(subtotal),
            fmt(profit),
            fmt(cost)
        ])

    headers = ['Date', 'Total Collected (₹)', 'Subtotal (₹)', 'Profit (₹)', 'Cost (₹)']
    print("\n------ DAY-WISE PROFIT REPORT ------")
    print(tabulate(report, headers=headers, tablefmt='grid'))
    print()

# ---------------- USER FUNCTIONS ----------------
def user_login():
    mobile = input("Enter your mobile number: ")
    cur.execute("SELECT user_id, name FROM users WHERE mobile=%s", (mobile,))
    user = cur.fetchone()
    if user:
        print(f"\n👋 Welcome back, {user[1]}!\n")
        return user[0]
    else:
        name = input("Enter your name: ")
        cur.execute("INSERT INTO users (name, mobile) VALUES (%s, %s)", (name, mobile))
        conn.commit()
        cur.execute("SELECT LAST_INSERT_ID()")
        user_id = cur.fetchone()[0]
        print(f"\n👋 Welcome, {name}!\n")
        return user_id

def add_to_cart(user_id):
    menu_items = view_menu()
    if not menu_items:
        return
    item_id = input("Enter item ID to add to cart: ")
    qty = int(input("Enter quantity: "))
    cur.execute("INSERT INTO cart (user_id, item_id, quantity) VALUES (%s, %s, %s)", (user_id, item_id, qty))
    conn.commit()
    print("✅ Item added to cart!\n")

def view_cart(user_id):
    """User can view all items currently in their cart."""
    cur.execute("""
        SELECT m.item_name, m.price, c.quantity, (m.price * c.quantity) AS total
        FROM cart c
        JOIN menu m ON c.item_id = m.item_id
        WHERE c.user_id = %s
    """, (user_id,))
    rows = cur.fetchall()
    if not rows:
        print("🛒 Your cart is empty.\n")
        return
    headers = ['Item Name', 'Price (₹)', 'Quantity', 'Total (₹)']
    print("\n------ YOUR CART ------")
    print(tabulate(rows, headers=headers, tablefmt='grid'))
    total_cart_value = sum(Decimal(r[3]) for r in rows)
    print(f"\nTotal Cart Value (without GST or Profit): ₹{fmt(total_cart_value)}\n")

def modify_cart(user_id):
    cur.execute("""
        SELECT c.cart_id, m.item_name, c.quantity 
        FROM cart c 
        JOIN menu m ON c.item_id = m.item_id 
        WHERE c.user_id=%s
    """, (user_id,))
    rows = cur.fetchall()
    if not rows:
        print("Your cart is empty.\n")
        return
    headers = ['Cart ID', 'Item Name', 'Quantity']
    print("\n------ YOUR CART ------")
    print(tabulate(rows, headers=headers, tablefmt='grid'))

    cid = input("Enter cart ID to modify/delete: ")
    action = input("Enter 'm' to modify quantity or 'd' to delete: ").lower()
    if action == 'm':
        qty = int(input("Enter new quantity: "))
        cur.execute("UPDATE cart SET quantity=%s WHERE cart_id=%s", (qty, cid))
    elif action == 'd':
        cur.execute("DELETE FROM cart WHERE cart_id=%s", (cid,))
    conn.commit()
    print("✅ Cart updated!\n")

def generate_bill(user_id):
    cur.execute("""
        SELECT m.item_name, m.price, c.quantity 
        FROM cart c 
        JOIN menu m ON c.item_id = m.item_id 
        WHERE c.user_id=%s
    """, (user_id,))
    rows = cur.fetchall()
    if not rows:
        print("Your cart is empty.\n")
        return

    bill_data = []
    subtotal = Decimal('0')
    for r in rows:
        item_name = r[0]
        base_price = Decimal(r[1])
        qty = r[2]

        # Apply 20% profit
        profit_price = base_price * Decimal('1.20')
        amount = profit_price * qty
        subtotal += amount
        bill_data.append([item_name, qty, fmt(base_price), fmt(profit_price), fmt(amount)])

    gst = subtotal * Decimal('0.05')
    net_total = subtotal + gst

    headers = ['Item', 'Qty', 'Base Price (₹)', 'Price +20% Profit (₹)', 'Amount (₹)']
    print("\n------ BILL DETAILS ------")
    print(tabulate(bill_data, headers=headers, tablefmt='grid'))

    print(f"\nSubtotal (with 20% profit): ₹{fmt(subtotal)}")
    print(f"GST (5%): ₹{fmt(gst)}")
    print(f"Total Payable: ₹{fmt(net_total)}\n")

    cur.execute("INSERT INTO orders (user_id, order_date, total_amount) VALUES (%s, %s, %s)",
                (user_id, date.today(), net_total))
    cur.execute("DELETE FROM cart WHERE user_id=%s", (user_id,))
    conn.commit()
    print("✅ Order placed successfully!\n")

# ---------------- MENUS ----------------
def admin_menu():
    while True:
        print("""
--- ADMIN MENU ---
1. Add Menu Item
2. Delete Menu Item
3. Modify Menu
4. View Menu
5. View All Orders
6. View User Bills
7. Day-wise Profit
8. Logout
""")
        ch = input("Enter your choice: ")
        if ch == '1': add_menu()
        elif ch == '2': delete_menu()
        elif ch == '3': modify_menu()
        elif ch == '4': view_menu()
        elif ch == '5': view_all_orders()
        elif ch == '6': view_user_bills()
        elif ch == '7': day_wise_profit()
        elif ch == '8':
            print("Logging out...\n")
            break
        else:
            print("Invalid choice!\n")

def user_menu(user_id):
    while True:
        print("""
--- USER MENU ---
1. View Menu
2. Add to Cart
3. View Cart
4. Modify Cart
5. Generate Bill
6. Logout
""")
        ch = input("Enter your choice: ")
        if ch == '1': view_menu()
        elif ch == '2': add_to_cart(user_id)
        elif ch == '3': view_cart(user_id)
        elif ch == '4': modify_cart(user_id)
        elif ch == '5': generate_bill(user_id)
        elif ch == '6':
            print("Logging out...\n")
            break
        else:
            print("Invalid choice!\n")

# ---------------- MAIN ----------------
def main():
    while True:
        print("===== RESTAURANT MANAGEMENT SYSTEM =====\n")
        print("1. Admin Login")
        print("2. User Login")
        print("3. Exit\n")
        choice = input("Enter your choice (1/2/3): ").strip()

        if choice == '1':
            uname = input("Enter admin username: ")
            pwd = input("Enter admin password: ")
            cur.execute("SELECT * FROM admin WHERE username=%s AND password=%s", (uname, pwd))
            if cur.fetchone():
                print("\n✅ Admin login successful!\n")
                admin_menu()
            else:
                print("❌ Invalid admin credentials!\n")

        elif choice == '2':
            user_id = user_login()
            user_menu(user_id)

        elif choice == '3':
            print("Thank you for using the Restaurant Management System!")
            break
        else:
            print("Invalid selection. Please try again.\n")

# ---------------- RUN PROGRAM ----------------
if __name__ == "__main__":
    main()
