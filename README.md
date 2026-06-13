# Kajer Bua Lagbe - Flask + SQLite Project

A beginner-friendly but professional homemaker searching app and management website.

## Main Features

### Customer

- Register and login as customer
- Search homemakers by keyword, location and category
- View worker profile, skills, rate and reviews
- Send booking/hire request
- Customer dashboard with booking history
- Notification panel for booking status updates

### Worker / Kajer Bua

- Self-registration system for kajer bua / homemaker
- Worker profile created automatically after registration
- Worker dashboard
- Hire request notification when a customer books that worker
- View customer booking details: service, date, time, address, phone
- Edit own worker profile, skills, availability and rates
- View public profile

### Admin

- Admin login
- Admin dashboard with total customers, workers and bookings
- Add workers manually
- See self-registered workers
- Activate/deactivate workers
- Approve, reject or complete booking requests
- Booking status update sends notifications to customer and worker

## Demo Admin Login

```text
Email: admin@kajerbua.com
Password: admin123
```

## How to Run

```bash
pip install -r requirements.txt
python app.py
```

Then open:

```text
http://127.0.0.1:5000
```

## Project Structure

```text
kajer_bua_lagbe/
├── app.py
├── requirements.txt
├── kajer_bua.db          # auto-created after running app.py
├── static/
│   ├── css/style.css
│   └── js/main.js
└── templates/
    ├── index.html
    ├── search.html
    ├── worker_detail.html
    ├── register.html
    ├── worker_register.html
    ├── login.html
    ├── dashboard.html
    ├── worker_dashboard.html
    ├── worker_edit_profile.html
    ├── admin_dashboard.html
    ├── admin_workers.html
    └── admin_bookings.html
```

## Important Note

Notifications go to a worker only when the worker registered using the worker registration form because that creates a login account linked with the worker profile. Admin-added demo workers do not have worker login accounts unless you add a user link manually.
<img width="1600" height="1600" alt="Image" src="https://github.com/user-attachments/assets/ecb54f17-e580-4f42-addd-6db36ad355ee" />
