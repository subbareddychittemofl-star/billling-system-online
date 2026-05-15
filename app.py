from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import urllib.parse
import os

app = Flask(__name__)

# SECRET KEY
app.secret_key = "billing_secret_key"


# CREATE DATABASE
def init_db():

    conn = sqlite3.connect('billing.db')

    cursor = conn.cursor()

    cursor.execute('''

        CREATE TABLE IF NOT EXISTS bills (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            customer TEXT,

            phone TEXT,

            bill TEXT

        )

    ''')

    conn.commit()

    conn.close()


# INITIALIZE DATABASE
init_db()


# GENERATE WHATSAPP LINK
def generate_whatsapp_link(phone, message):

    phone_number = phone.strip()

    # ADD INDIA COUNTRY CODE
    if not phone_number.startswith("91"):

        phone_number = "91" + phone_number

    encoded_message = urllib.parse.quote(message)

    whatsapp_url = f"https://wa.me/{phone_number}?text={encoded_message}"

    return whatsapp_url


# LOGIN PAGE
@app.route('/login', methods=['GET', 'POST'])
def login():

    error = ""

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        if username == "admin" and password == "1234":

            session['user'] = username

            return redirect(url_for('home'))

        else:

            error = "Invalid Username or Password"

    return render_template(
        'login.html',
        error=error
    )


# HOME PAGE
@app.route('/')
def home():

    if 'user' not in session:

        return redirect(url_for('login'))

    return render_template('index.html')


# BILL PAGE
@app.route('/bill', methods=['POST'])
def bill():

    if 'user' not in session:

        return redirect(url_for('login'))

    customer = request.form['customer']
    phone = request.form['phone']

    products = request.form.getlist('product')
    quantities = request.form.getlist('quantity')
    prices = request.form.getlist('price')

    bill_text = f"""
=================================

        SUPERMARKET BILL

=================================

Customer Name : {customer}

Phone Number  : {phone}

---------------------------------
"""

    grand_total = 0

    for i in range(len(products)):

        product = products[i]
        quantity = float(quantities[i])
        price = float(prices[i])

        subtotal = quantity * price

        grand_total += subtotal

        bill_text += f"""

Product : {product}

Quantity : {quantity}

Price : ₹{price}

Subtotal : ₹{subtotal}

---------------------------------
"""

    gst = grand_total * 0.05
    final_total = grand_total + gst

    bill_text += f"""

GST (5%) : ₹{gst:.2f}

TOTAL AMOUNT : ₹{final_total:.2f}

=================================

Thank You Visit Again 😊

=================================
"""

    # SAVE BILL TO DATABASE
    conn = sqlite3.connect('billing.db')

    cursor = conn.cursor()

    cursor.execute(

        "INSERT INTO bills (customer, phone, bill) VALUES (?, ?, ?)",

        (customer, phone, bill_text)

    )

    conn.commit()

    conn.close()

    # GENERATE WHATSAPP LINK
    whatsapp_link = generate_whatsapp_link(
        phone,
        bill_text
    )

    return render_template(
        'result.html',
        bill=bill_text,
        whatsapp_link=whatsapp_link
    )


# BILL HISTORY PAGE
@app.route('/history')
def history():

    if 'user' not in session:

        return redirect(url_for('login'))

    conn = sqlite3.connect('billing.db')

    cursor = conn.cursor()

    cursor.execute("SELECT * FROM bills ORDER BY id DESC")

    bills = cursor.fetchall()

    conn.close()

    return render_template(
        'history.html',
        bills=bills
    )


# SEARCH PAGE
@app.route('/search', methods=['GET', 'POST'])
def search():

    if 'user' not in session:

        return redirect(url_for('login'))

    bills = []

    if request.method == 'POST':

        keyword = request.form['keyword']

        conn = sqlite3.connect('billing.db')

        cursor = conn.cursor()

        cursor.execute(

            """

            SELECT * FROM bills

            WHERE customer LIKE ?

            OR phone LIKE ?

            ORDER BY id DESC

            """,

            (
                '%' + keyword + '%',
                '%' + keyword + '%'
            )

        )

        bills = cursor.fetchall()

        conn.close()

    return render_template(
        'search.html',
        bills=bills
    )


# DELETE BILL
@app.route('/delete/<int:bill_id>')
def delete_bill(bill_id):

    if 'user' not in session:

        return redirect(url_for('login'))

    conn = sqlite3.connect('billing.db')

    cursor = conn.cursor()

    cursor.execute(

        "DELETE FROM bills WHERE id = ?",

        (bill_id,)

    )

    conn.commit()

    conn.close()

    return redirect(url_for('history'))


# LOGOUT
@app.route('/logout')
def logout():

    session.pop('user', None)

    return redirect(url_for('login'))


# RUN WEBSITE
if __name__ == '__main__':

    port = int(os.environ.get("PORT", 5000))

    app.run(
        host='0.0.0.0',
        port=port
    )