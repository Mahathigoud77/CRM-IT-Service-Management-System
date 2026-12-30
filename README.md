# Customer Relationship & IT Service Request Management System

A web-based CRM and IT Service Management application developed using Python, Flask, SQLAlchemy, HTML and CSS.

## Project Overview

This project helps manage customer information and IT support requests through a centralized web application. It includes role-based access for Admin and Staff users, ticket assignment, status tracking and activity history.

This is an independent portfolio project, not an official ZSOFT project or client implementation.

## Technologies Used
- Python
- Flask
- Flask-SQLAlchemy
- Flask-Login
- SQLite
- MySQL-compatible configuration
- HTML
- CSS
- Bootstrap

## Key Features
- User registration and login
- Password hashing
- Admin and Staff role management
- Customer record management
- IT support ticket creation
- Ticket categories and priorities
- Ticket status tracking
- Dashboard with customer and ticket counts
- Ticket filtering by status
- Admin ticket assignment to Staff
- Staff-specific ticket visibility
- Ticket history with status and assignment changes
- User and timestamp tracking in ticket history

## User Roles

### Admin
- Manage users and their roles
- View and manage all tickets
- Assign tickets to Staff members
- Track ticket status and activity history

### Staff
- View assigned tickets
- Update the status of assigned tickets
- View history of assigned tickets

## Installation and Setup (Windows)

### 1. Clone the Repository
```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### 2. Navigate to the Project Folder
```bash
cd zsoft_aligned_crm_project
```

### 3. Create a Virtual Environment
```bash
python -m venv venv
```

### 4. Activate the Environment
```bash
venv\Scripts\activate
```

### 5. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 6. Run the Application
```bash
python app.py
```

### 7. Open in Browser
```text
http://127.0.0.1:5000
```

Register an account to start using the application. New registrations receive the Staff role by default. An Admin account must be configured by the project administrator.

## Database
- SQLite is used by default.
- MySQL can be configured using the application's `DATABASE_URL` setting.
- Database tables are created automatically when the application starts.

## Project Purpose

This project demonstrates practical knowledge of Python web development, database integration, authentication, role-based access control and IT service request management.

## Author
Mahathi Vempalli

B.Tech – Artificial Intelligence and Data Science
