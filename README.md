# Performance Management System

A Flask + SQLite web application for managing employee performance reviews.

## Features
- Role-based login: Admin, Manager/TL, Employee
- Add, Edit, Delete reviews
- Filter by employee, period, date range, rating
- Statistics dashboard
- Pagination

## Demo Credentials
| Role | Email | Password |
|------|-------|----------|
| Admin | admin@vibgyor.com | admin123 |
| Manager | rahul@vibgyor.com | rahul123 |
| TL | priya@vibgyor.com | priya123 |
| Employee | aditya@vibgyor.com | aditya123 |

## Local Setup
```bash
pip install -r requirements.txt
python app.py
```
Visit: http://localhost:5000

## Deploy on Render (Free)
1. Push code to GitHub
2. Go to https://render.com → New Web Service
3. Connect your GitHub repo
4. Build Command: `pip install -r requirements.txt`
5. Start Command: `gunicorn app:app`
6. Click Deploy!
