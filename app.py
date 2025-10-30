from flask import Flask, render_template, request, redirect, session, flash, url_for
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# Database setup
def init_db():
    conn = sqlite3.connect('anna.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT,
                    role TEXT
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS donations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    donor_id INTEGER,
                    food_item TEXT,
                    quantity TEXT,
                    location TEXT,
                    expiry TEXT,
                    claimed_by INTEGER DEFAULT NULL
                )''')
    conn.commit()
    conn.close()

init_db()

# Routes
@app.route('/')
def home():
    return redirect('/login')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        conn = sqlite3.connect('anna.db')
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", (username, password, role))
            conn.commit()
            flash('Registered successfully! Please log in.', 'success')
            return redirect('/login')
        except:
            flash('Username already exists!', 'danger')
        finally:
            conn.close()
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect('anna.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()
        if user:
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['role'] = user[3]
            return redirect('/dashboard')
        else:
            flash('Invalid credentials!', 'danger')
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')
    if session['role'] == 'donor':
        return redirect('/donate')
    elif session['role'] == 'ngo':
        return redirect('/food-list')

@app.route('/donate', methods=['GET', 'POST'])
def donate():
    if 'user_id' not in session or session['role'] != 'donor':
        flash('Access denied!', 'danger')
        return redirect('/login')
    if request.method == 'POST':
        food_item = request.form['food_item']
        quantity = request.form['quantity']
        location = request.form['location']
        expiry = request.form['expiry']
        conn = sqlite3.connect('anna.db')
        c = conn.cursor()
        c.execute("INSERT INTO donations (donor_id, food_item, quantity, location, expiry) VALUES (?, ?, ?, ?, ?)",
                  (session['user_id'], food_item, quantity, location, expiry))
        conn.commit()
        conn.close()
        flash('Donation posted!', 'success')
    return render_template('donate.html')

@app.route('/food-list')
def food_list():
    if 'user_id' not in session or session['role'] != 'ngo':
        flash('Access denied!', 'danger')
        return redirect('/login')
    conn = sqlite3.connect('anna.db')
    c = conn.cursor()
    c.execute("SELECT d.id, u.username, d.food_item, d.quantity, d.location, d.expiry FROM donations d JOIN users u ON d.donor_id=u.id WHERE d.claimed_by IS NULL")
    donations = c.fetchall()
    conn.close()
    return render_template('food_list.html', donations=donations)

@app.route('/claim/<int:donation_id>')
def claim(donation_id):
    if 'user_id' not in session or session['role'] != 'ngo':
        flash('Access denied!', 'danger')
        return redirect('/login')
    conn = sqlite3.connect('anna.db')
    c = conn.cursor()
    c.execute("UPDATE donations SET claimed_by = ? WHERE id = ? AND claimed_by IS NULL", (session['user_id'], donation_id))
    conn.commit()
    if c.rowcount:
        flash('Food claimed successfully!', 'success')
    else:
        flash('Already claimed by someone else.', 'warning')
    conn.close()
    return redirect('/food-list')

@app.route('/claimed-list')
def claimed_list():
    if 'user_id' not in session or session['role'] != 'ngo':
        flash('Access denied!', 'danger')
        return redirect('/login')
    conn = sqlite3.connect('anna.db')
    c = conn.cursor()
    c.execute('''SELECT d.food_item, d.quantity, d.location, d.expiry, u.username
                 FROM donations d
                 JOIN users u ON d.donor_id = u.id
                 WHERE d.claimed_by = ?''', (session['user_id'],))
    items = c.fetchall()
    conn.close()
    return render_template('claimed_list.html', items=items)

@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out!", 'info')
    return redirect('/login')

if __name__ == '__main__':
    app.run(debug=True)
