from flask import Flask, render_template, request, redirect, session
import pyodbc

app = Flask(__name__)
app.secret_key = 'secret123'

# 🔌 DB Connection
conn = pyodbc.connect(
    'DRIVER={SQL Server};'
    'SERVER=localhost\\SQLEXPRESS;'
    'DATABASE=LoanRiskDB;'
    'Trusted_Connection=yes;'
)
cursor = conn.cursor()

# 🔐 LOGIN
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        cursor.execute("SELECT * FROM Users WHERE username=? AND password=?", (username, password))
        user = cursor.fetchone()

        if user:
            session['user'] = username
            return redirect('/home')
        else:
            return "Invalid Credentials ❌"

    return render_template('login.html')


# 🏠 HOME
@app.route('/home')
def home():
    if 'user' not in session:
        return redirect('/')
    return render_template('index.html')


# 🔍 PREDICT
@app.route('/predict', methods=['POST'])
def predict():
    if 'user' not in session:
        return redirect('/')

    name = request.form['name']
    income = int(request.form['income'])
    loan = int(request.form['loan'])

    if income < 20000 and loan > 500000:
        risk = "High Risk"
    elif income < 50000:
        risk = "Medium Risk"
    else:
        risk = "Low Risk"

    cursor.execute(
        "INSERT INTO Customers (name, income, loan_amount, risk) VALUES (?, ?, ?, ?)",
        (name, income, loan, risk)
    )
    conn.commit()

    return redirect('/customers')


# 📊 CUSTOMERS
@app.route('/customers')
def customers():
    if 'user' not in session:
        return redirect('/')

    name = request.args.get('name')
    risk = request.args.get('risk')

    query = "SELECT * FROM Customers WHERE 1=1"
    params = []

    if name:
        query += " AND name LIKE ?"
        params.append(f"%{name}%")

    if risk and risk != "All":
        query += " AND risk = ?"
        params.append(risk)

    cursor.execute(query, params)
    data = cursor.fetchall()

    return render_template('customers.html', customers=data)


# 🗑️ DELETE
@app.route('/delete/<int:id>')
def delete(id):
    cursor.execute("DELETE FROM Customers WHERE id=?", (id,))
    conn.commit()
    return redirect('/customers')


# ✏️ EDIT
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit(id):
    if request.method == 'POST':
        name = request.form['name']
        income = int(request.form['income'])
        loan = int(request.form['loan'])

        if income < 20000 and loan > 500000:
            risk = "High Risk"
        elif income < 50000:
            risk = "Medium Risk"
        else:
            risk = "Low Risk"

        cursor.execute(
            "UPDATE Customers SET name=?, income=?, loan_amount=?, risk=? WHERE id=?",
            (name, income, loan, risk, id)
        )
        conn.commit()
        return redirect('/customers')

    cursor.execute("SELECT * FROM Customers WHERE id=?", (id,))
    customer = cursor.fetchone()
    return render_template('edit.html', c=customer)


# 📊 DASHBOARD
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/')

    cursor.execute("SELECT COUNT(*) FROM Customers")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM Customers WHERE risk='High Risk'")
    high = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM Customers WHERE risk='Medium Risk'")
    medium = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM Customers WHERE risk='Low Risk'")
    low = cursor.fetchone()[0]

    return render_template('dashboard.html', total=total, high=high, medium=medium, low=low)


# 🚪 LOGOUT
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/')


if __name__ == '__main__':
    app.run(debug=True)