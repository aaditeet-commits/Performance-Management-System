from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'vibgyor_performance_2024'

DB = 'performance.db'

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS employees (
        employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'Employee',
        department TEXT,
        reporting_to INTEGER,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS performance_review (
        review_id INTEGER PRIMARY KEY AUTOINCREMENT,
        review_title VARCHAR(100) NOT NULL,
        review_date DATE NOT NULL,
        employee_id INTEGER NOT NULL,
        reviewed_by INTEGER NOT NULL,
        review_period VARCHAR(100) NOT NULL,
        rating INTEGER NOT NULL,
        comments VARCHAR(300),
        created_by DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_by DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
        FOREIGN KEY (reviewed_by) REFERENCES employees(employee_id)
    )''')
    # Seed data
    c.execute("SELECT COUNT(*) FROM employees")
    if c.fetchone()[0] == 0:
        employees = [
            ('Admin User', 'admin@vibgyor.com', 'admin123', 'Admin', 'Management', None),
            ('Rahul Sharma', 'rahul@vibgyor.com', 'rahul123', 'Manager', 'Engineering', 1),
            ('Priya Patel', 'priya@vibgyor.com', 'priya123', 'TL', 'Engineering', 2),
            ('Aditya Singh', 'aditya@vibgyor.com', 'aditya123', 'Employee', 'Engineering', 3),
            ('Nikhil Sharma', 'nikhil@vibgyor.com', 'nikhil123', 'Employee', 'Engineering', 3),
            ('Sneha Gupta', 'sneha@vibgyor.com', 'sneha123', 'Employee', 'HR', 2),
        ]
        c.executemany("INSERT INTO employees (name, email, password, role, department, reporting_to) VALUES (?,?,?,?,?,?)", employees)
        reviews = [
            ('Assignment Task Review', '2024-06-13', 4, 3, 'Monthly', 6, 'Good performance this month.'),
            ('Connecting with student', '2024-06-18', 5, 3, 'Quarterly', 5, 'Needs improvement in communication.'),
            ('Annual Performance', '2024-03-15', 4, 1, 'Annual', 8, 'Excellent year overall.'),
            ('Q1 Review', '2024-04-10', 5, 2, 'Quarterly', 7, 'On track with goals.'),
            ('Monthly Check', '2024-05-20', 6, 3, 'Monthly', 4, 'Below expectations.'),
            ('Mid-year Review', '2024-07-01', 4, 1, 'Annual', 9, 'Outstanding performance.'),
        ]
        c.executemany("INSERT INTO performance_review (review_title, review_date, employee_id, reviewed_by, review_period, rating, comments) VALUES (?,?,?,?,?,?,?)", reviews)
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        conn = get_db()
        user = conn.execute("SELECT * FROM employees WHERE email=? AND password=?", (email, password)).fetchone()
        conn.close()
        if user:
            session['user_id'] = user['employee_id']
            session['user_name'] = user['name']
            session['user_role'] = user['role']
            return redirect(url_for('dashboard'))
        flash('Invalid email or password')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db()
    uid = session['user_id']
    role = session['user_role']

    # Filters
    emp_filter = request.args.get('employee', '')
    period_filter = request.args.get('period', '')
    from_date = request.args.get('from_date', '')
    to_date = request.args.get('to_date', '')
    rating_filter = request.args.get('rating', '')
    page = int(request.args.get('page', 1))
    per_page = 5

    query = '''SELECT pr.*, e.name as employee_name, r.name as reviewer_name
               FROM performance_review pr
               JOIN employees e ON pr.employee_id = e.employee_id
               JOIN employees r ON pr.reviewed_by = r.employee_id
               WHERE 1=1'''
    params = []

    if role == 'Employee':
        query += ' AND pr.employee_id = ?'
        params.append(uid)
    elif role in ('Manager', 'TL'):
        query += ' AND pr.reviewed_by = ?'
        params.append(uid)

    if emp_filter:
        query += ' AND e.name LIKE ?'
        params.append(f'%{emp_filter}%')
    if period_filter:
        query += ' AND pr.review_period = ?'
        params.append(period_filter)
    if from_date:
        query += ' AND pr.review_date >= ?'
        params.append(from_date)
    if to_date:
        query += ' AND pr.review_date <= ?'
        params.append(to_date)
    if rating_filter == '1-5':
        query += ' AND pr.rating BETWEEN 1 AND 5'
    elif rating_filter == '6-8':
        query += ' AND pr.rating BETWEEN 6 AND 8'
    elif rating_filter == '9+':
        query += ' AND pr.rating >= 9'

    all_reviews = conn.execute(query, params).fetchall()
    total = len(all_reviews)
    total_pages = max(1, (total + per_page - 1) // per_page)
    reviews = all_reviews[(page-1)*per_page : page*per_page]

    # Stats
    stats_query = '''SELECT review_period, COUNT(*) as cnt FROM performance_review WHERE 1=1'''
    stats_params = []
    if role == 'Employee':
        stats_query += ' AND employee_id=?'
        stats_params.append(uid)
    elif role in ('Manager', 'TL'):
        stats_query += ' AND reviewed_by=?'
        stats_params.append(uid)
    stats_query += ' GROUP BY review_period'
    period_stats = conn.execute(stats_query, stats_params).fetchall()

    rating_stats_query = stats_query.replace(
        'review_period, COUNT(*) as cnt', 
        "CASE WHEN rating BETWEEN 1 AND 5 THEN 'Between 1-5' WHEN rating BETWEEN 6 AND 8 THEN 'Between 6-8' ELSE 'Above 9' END as rating_range, COUNT(*) as cnt"
    ).replace('GROUP BY review_period', 'GROUP BY rating_range')
    rating_stats = conn.execute(rating_stats_query, stats_params).fetchall()

    # Employees for filter (subordinates only)
    if role == 'Admin':
        employees = conn.execute("SELECT * FROM employees WHERE role='Employee'").fetchall()
    elif role in ('Manager', 'TL'):
        employees = conn.execute("SELECT * FROM employees WHERE reporting_to=?", (uid,)).fetchall()
    else:
        employees = []

    conn.close()
    return render_template('dashboard.html',
        reviews=reviews, employees=employees, period_stats=period_stats,
        rating_stats=rating_stats, page=page, total_pages=total_pages,
        filters={'employee': emp_filter, 'period': period_filter,
                 'from_date': from_date, 'to_date': to_date, 'rating': rating_filter})

@app.route('/add_review', methods=['GET', 'POST'])
@login_required
def add_review():
    role = session['user_role']
    if role == 'Employee':
        flash('Access denied.')
        return redirect(url_for('dashboard'))
    conn = get_db()
    uid = session['user_id']
    if role == 'Admin':
        employees = conn.execute("SELECT * FROM employees WHERE role='Employee'").fetchall()
    else:
        employees = conn.execute("SELECT * FROM employees WHERE reporting_to=?", (uid,)).fetchall()
    if request.method == 'POST':
        conn.execute('''INSERT INTO performance_review 
            (review_title, review_date, employee_id, reviewed_by, review_period, rating, comments, created_by, updated_by)
            VALUES (?,?,?,?,?,?,?,?,?)''',
            (request.form['review_title'], request.form['review_date'],
             request.form['employee_id'], uid, request.form['review_period'],
             request.form['rating'], request.form['comments'],
             datetime.now(), datetime.now()))
        conn.commit()
        conn.close()
        flash('Review added successfully!')
        return redirect(url_for('dashboard'))
    conn.close()
    return render_template('add_review.html', employees=employees)

@app.route('/edit_review/<int:review_id>', methods=['GET', 'POST'])
@login_required
def edit_review(review_id):
    role = session['user_role']
    if role == 'Employee':
        flash('Access denied.')
        return redirect(url_for('dashboard'))
    conn = get_db()
    uid = session['user_id']
    review = conn.execute("SELECT * FROM performance_review WHERE review_id=?", (review_id,)).fetchone()
    if role == 'Admin':
        employees = conn.execute("SELECT * FROM employees WHERE role='Employee'").fetchall()
    else:
        employees = conn.execute("SELECT * FROM employees WHERE reporting_to=?", (uid,)).fetchall()
    if request.method == 'POST':
        conn.execute('''UPDATE performance_review SET review_title=?, review_date=?, employee_id=?,
            review_period=?, rating=?, comments=?, updated_by=? WHERE review_id=?''',
            (request.form['review_title'], request.form['review_date'],
             request.form['employee_id'], request.form['review_period'],
             request.form['rating'], request.form['comments'],
             datetime.now(), review_id))
        conn.commit()
        conn.close()
        flash('Review updated successfully!')
        return redirect(url_for('dashboard'))
    conn.close()
    return render_template('edit_review.html', review=review, employees=employees)

@app.route('/delete_review/<int:review_id>')
@login_required
def delete_review(review_id):
    role = session['user_role']
    if role == 'Employee':
        flash('Access denied.')
        return redirect(url_for('dashboard'))
    conn = get_db()
    conn.execute("DELETE FROM performance_review WHERE review_id=?", (review_id,))
    conn.commit()
    conn.close()
    flash('Review deleted.')
    return redirect(url_for('dashboard'))

# Always initialize DB on startup (important for Render/gunicorn)
init_db()

if __name__ == '__main__':
    app.run(debug=True)
