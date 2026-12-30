import os
from datetime import datetime
from functools import wraps

import click

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-key")
# Set DATABASE_URL for MySQL; SQLite is used by default for easy local testing.
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL", "sqlite:///service_crm.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"


def admin_required(view_func):
    """Allow access only to logged-in users whose role is admin."""
    @wraps(view_func)
    @login_required
    def wrapped_view(*args, **kwargs):
        if current_user.role != "admin":
            flash("You do not have permission to access that page.", "danger")
            return redirect(url_for("dashboard"))
        return view_func(*args, **kwargs)
    return wrapped_view


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="staff", nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150))
    phone = db.Column(db.String(30))
    company = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Ticket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(40), nullable=False)
    priority = db.Column(db.String(20), default="Medium", nullable=False)
    status = db.Column(db.String(30), default="Open", nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    assigned_to_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    customer = db.relationship("Customer", backref="tickets")
    owner = db.relationship("User", foreign_keys=[created_by], backref="created_tickets")
    assigned_to = db.relationship("User", foreign_keys=[assigned_to_id], backref="assigned_tickets")


class TicketHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("ticket.id"), nullable=False)
    changed_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    action = db.Column(db.String(80), nullable=False)
    old_value = db.Column(db.String(200))
    new_value = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    ticket = db.relationship("Ticket", backref=db.backref("history", lazy=True, cascade="all, delete-orphan"))
    changed_by = db.relationship("User", backref="ticket_history_entries")


def add_ticket_history(ticket, action, old_value=None, new_value=None):
    entry = TicketHistory(
        ticket_id=ticket.id,
        changed_by_id=current_user.id,
        action=action,
        old_value=old_value,
        new_value=new_value,
    )
    db.session.add(entry)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@app.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email and a password of at least 8 characters.", "danger")
            return render_template("register.html")
        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "danger")
            return render_template("register.html")
        user = User(name=name, email=email, role="staff")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Account created. Welcome!", "success")
        return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    counts = {
        "customers": Customer.query.count(),
        "total": Ticket.query.count(),
        "open": Ticket.query.filter_by(status="Open").count(),
        "progress": Ticket.query.filter_by(status="In Progress").count(),
        "resolved": Ticket.query.filter_by(status="Resolved").count(),
    }
    recent = Ticket.query.order_by(Ticket.created_at.desc()).limit(8).all()
    return render_template("dashboard.html", counts=counts, recent=recent)


@app.route("/customers", methods=["GET", "POST"])
@login_required
def customers():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Customer name is required.", "danger")
        else:
            customer = Customer(
                name=name,
                email=request.form.get("email", "").strip(),
                phone=request.form.get("phone", "").strip(),
                company=request.form.get("company", "").strip(),
            )
            db.session.add(customer)
            db.session.commit()
            flash("Customer added successfully.", "success")
        return redirect(url_for("customers"))
    items = Customer.query.order_by(Customer.name.asc()).all()
    return render_template("customers.html", customers=items)


@app.route("/tickets")
@login_required
def tickets():
    status = request.args.get("status", "")
    query = Ticket.query
    if current_user.role != "admin":
        query = query.filter_by(assigned_to_id=current_user.id)
    if status in {"Open", "In Progress", "Resolved"}:
        query = query.filter_by(status=status)
    items = query.order_by(Ticket.created_at.desc()).all()
    staff_users = User.query.filter_by(role="staff").order_by(User.name.asc()).all()
    return render_template(
        "tickets.html",
        tickets=items,
        selected_status=status,
        staff_users=staff_users,
    )


@app.route("/tickets/new", methods=["GET", "POST"])
@login_required
def new_ticket():
    customers = Customer.query.order_by(Customer.name.asc()).all()
    if not customers:
        flash("Add a customer before creating a ticket.", "warning")
        return redirect(url_for("customers"))
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        customer_id = request.form.get("customer_id", type=int)
        category = request.form.get("category", "Software")
        priority = request.form.get("priority", "Medium")
        customer = db.session.get(Customer, customer_id)
        if not title or not description or not customer:
            flash("Complete all required fields.", "danger")
        else:
            ticket = Ticket(
                title=title, description=description, customer=customer,
                category=category, priority=priority, created_by=current_user.id
            )
            db.session.add(ticket)
            db.session.flush()
            add_ticket_history(ticket, "Ticket created", None, f"Created by {current_user.name}")
            db.session.commit()
            flash(f"Ticket #{ticket.id} created.", "success")
            return redirect(url_for("tickets"))
    return render_template("new_ticket.html", customers=customers)


@app.route("/tickets/<int:ticket_id>/assign", methods=["POST"])
@admin_required
def assign_ticket(ticket_id):
    ticket = db.get_or_404(Ticket, ticket_id)
    staff_id = request.form.get("staff_id", type=int)

    if not staff_id:
        old_name = ticket.assigned_to.name if ticket.assigned_to else "Unassigned"
        if ticket.assigned_to_id is not None:
            ticket.assigned_to = None
            add_ticket_history(ticket, "Assignment changed", old_name, "Unassigned")
            db.session.commit()
        flash(f"Ticket #{ticket.id} is now unassigned.", "success")
        return redirect(url_for("tickets"))

    staff_member = User.query.filter_by(id=staff_id, role="staff").first()
    if staff_member is None:
        flash("Please select a valid Staff account.", "danger")
        return redirect(url_for("tickets"))

    old_name = ticket.assigned_to.name if ticket.assigned_to else "Unassigned"
    if ticket.assigned_to_id != staff_member.id:
        ticket.assigned_to = staff_member
        add_ticket_history(ticket, "Assignment changed", old_name, staff_member.name)
        db.session.commit()
    flash(f"Ticket #{ticket.id} assigned to {staff_member.name}.", "success")
    return redirect(url_for("tickets"))


@app.route("/tickets/<int:ticket_id>/update", methods=["POST"])
@login_required
def update_ticket(ticket_id):
    ticket = db.get_or_404(Ticket, ticket_id)
    if current_user.role != "admin" and ticket.assigned_to_id != current_user.id:
        flash("You can update only tickets assigned to you.", "danger")
        return redirect(url_for("tickets"))
    status = request.form.get("status")
    if status in {"Open", "In Progress", "Resolved"}:
        old_status = ticket.status
        if old_status != status:
            ticket.status = status
            add_ticket_history(ticket, "Status changed", old_status, status)
            db.session.commit()
        flash(f"Ticket #{ticket.id} updated.", "success")
    else:
        flash("Invalid ticket status.", "danger")
    return redirect(request.referrer or url_for("tickets"))


@app.route("/tickets/<int:ticket_id>/history")
@login_required
def ticket_history(ticket_id):
    ticket = db.get_or_404(Ticket, ticket_id)
    if current_user.role != "admin" and ticket.assigned_to_id != current_user.id:
        flash("You can view history only for tickets assigned to you.", "danger")
        return redirect(url_for("tickets"))
    history_items = TicketHistory.query.filter_by(ticket_id=ticket.id).order_by(
        TicketHistory.created_at.desc(), TicketHistory.id.desc()
    ).all()
    return render_template("ticket_history.html", ticket=ticket, history_items=history_items)


@app.route("/admin/users")
@admin_required
def manage_users():
    users = User.query.order_by(User.name.asc()).all()
    return render_template("users.html", users=users)


@app.route("/admin/users/<int:user_id>/role", methods=["POST"])
@admin_required
def update_user_role(user_id):
    user = db.get_or_404(User, user_id)
    new_role = request.form.get("role", "").strip().lower()

    if new_role not in {"admin", "staff"}:
        flash("Please choose a valid role.", "danger")
        return redirect(url_for("manage_users"))

    if user.id == current_user.id and new_role != "admin":
        flash("You cannot remove your own Admin role while signed in.", "warning")
        return redirect(url_for("manage_users"))

    if user.role == "admin" and new_role == "staff":
        admin_count = User.query.filter_by(role="admin").count()
        if admin_count <= 1:
            flash("The last Admin account cannot be changed to Staff.", "warning")
            return redirect(url_for("manage_users"))

    user.role = new_role
    db.session.commit()
    flash(f"{user.name}'s role was updated to {new_role.title()}.", "success")
    return redirect(url_for("manage_users"))


@app.cli.command("make-admin")
@click.argument("email")
def make_admin(email):
    """Promote an existing account to Admin (run from the project terminal)."""
    user = User.query.filter_by(email=email.strip().lower()).first()
    if user is None:
        raise click.ClickException("No account was found with that email. Register that account first.")
    user.role = "admin"
    db.session.commit()
    click.echo(f"{user.email} is now an Admin.")


@app.cli.command("init-db")
def init_db():
    """Create database tables."""
    db.create_all()
    print("Database tables created.")


def migrate_ticket_assignment_column():
    """Add the assignment column to an existing database without deleting records."""
    from sqlalchemy import inspect, text

    inspector = inspect(db.engine)
    if "ticket" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("ticket")}
    if "assigned_to_id" not in columns:
        with db.engine.begin() as connection:
            connection.execute(text("ALTER TABLE ticket ADD COLUMN assigned_to_id INTEGER"))


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        migrate_ticket_assignment_column()
    app.run(debug=True)
