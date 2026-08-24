from flask import Flask, render_template, request, redirect, url_for, session, flash
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash
from bson.objectid import ObjectId
import datetime
import os
from functools import wraps

app = Flask(__name__)
app.secret_key = 'supersecret_aventro_key' # In a real app, use os.urandom(24)

# MongoDB Connection
MONGO_URI = "mongodb+srv://umiraoutlook_db_user:umira123@cluster0.x4b4h0j.mongodb.net/?appName=Cluster0"
client = MongoClient(MONGO_URI)
db = client.aventro_crm

# Collections
users_col = db.users
leads_col = db.leads
tasks_col = db.tasks
notifications_col = db.notifications
messages_col = db.messages

# Decorators for Role-Based Access
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'danger')
                return redirect(url_for('login'))
            if session.get('role') != role:
                flash(f'Access denied. {role} role required.', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Setup default admin on startup if none exists
def setup_default_admin():
    if not users_col.find_one({'email': 'aventrotechsolutions@gmail.com'}):
        users_col.insert_one({
            'name': 'Admin User',
            'email': 'aventrotechsolutions@gmail.com',
            'password': generate_password_hash('admin123'),
            'role': 'Admin',
            'phone': '1234567890',
            'created_at': datetime.datetime.utcnow()
        })
setup_default_admin()

# Context processor to inject common variables
@app.context_processor
def inject_user():
    return dict(session_user_id=session.get('user_id'), session_role=session.get('role'), session_name=session.get('name'))

# Routes
@app.route('/')
def index():
    return render_template('index.html', is_home=True)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role') # Only 'BDE' or 'Developer' allowed through UI
        phone = request.form.get('phone')

        if not name or not email or not password or not role:
            flash('Please fill out all required fields.', 'danger')
            return redirect(url_for('register'))

        if users_col.find_one({'email': email}):
            flash('Email already registered.', 'danger')
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)
        
        user = {
            'name': name,
            'email': email,
            'password': hashed_password,
            'role': role,
            'phone': phone,
            'created_at': datetime.datetime.utcnow()
        }
        users_col.insert_one(user)
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = users_col.find_one({'email': email})
        if user and check_password_hash(user['password'], password):
            session['user_id'] = str(user['_id'])
            session['role'] = user['role']
            session['name'] = user['name']
            
            flash('Logged in successfully!', 'success')
            if user['role'] == 'Admin':
                return redirect(url_for('admin_dashboard'))
            elif user['role'] == 'BDE':
                return redirect(url_for('bde_dashboard'))
            elif user['role'] == 'Developer':
                return redirect(url_for('dev_dashboard'))
        else:
            flash('Invalid email or password.', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))

# ==============================
# BDE Routes
# ==============================
@app.route('/bde/dashboard')
@role_required('BDE')
def bde_dashboard():
    leads = list(leads_col.find({'bde_id': session['user_id']}).sort('created_at', -1))
    total_leads = len(leads)
    pending_leads = len([l for l in leads if l['status'] == 'Pending'])
    return render_template('bde_dashboard.html', leads=leads, total_leads=total_leads, pending_leads=pending_leads)

@app.route('/bde/add_lead', methods=['GET', 'POST'])
@role_required('BDE')
def add_lead():
    if request.method == 'POST':
        lead = {
            'bde_id': session['user_id'],
            'client_name': request.form.get('client_name'),
            'business_name': request.form.get('business_name'),
            'requirement': request.form.get('requirement'),
            'phone': request.form.get('phone'),
            'email': request.form.get('email'),
            'quoted_amount': float(request.form.get('quoted_amount') or 0),
            'status': 'Pending', # Pending, Assigned, Completed, Verified
            'priority': request.form.get('priority', 'Medium'),
            'follow_up_date': request.form.get('follow_up_date'),
            'notes': request.form.get('notes'),
            'created_at': datetime.datetime.utcnow(),
            'timeline': [{
                'action': 'Lead created by BDE',
                'by': session['name'],
                'date': datetime.datetime.utcnow()
            }]
        }
        leads_col.insert_one(lead)
        flash('Lead added successfully.', 'success')
        return redirect(url_for('bde_dashboard'))
    return render_template('add_lead.html')

@app.route('/bde/leads')
@role_required('BDE')
def bde_leads():
    leads = list(leads_col.find({'bde_id': session['user_id']}).sort('created_at', -1))
    return render_template('bde_leads.html', leads=leads)

# ==============================
# Admin Routes
# ==============================
@app.route('/admin/dashboard')
@role_required('Admin')
def admin_dashboard():
    bdes = list(users_col.find({'role': 'BDE'}))
    devs = list(users_col.find({'role': 'Developer'}))
    leads = list(leads_col.find().sort('created_at', -1))
    tasks = list(tasks_col.find().sort('created_at', -1))
    
    # Attach BDE info to leads
    for lead in leads:
        bde = next((u for u in bdes if str(u['_id']) == lead['bde_id']), None)
        lead['bde_name'] = bde['name'] if bde else 'Unknown'
        
    # Attach Dev and Lead info to tasks
    for task in tasks:
        dev = next((u for u in devs if str(u['_id']) == task['dev_id']), None)
        task['dev_name'] = dev['name'] if dev else 'Unknown'
        
    return render_template('admin_dashboard.html', bdes=bdes, devs=devs, leads=leads, tasks=tasks)

@app.route('/admin/assign_task/<lead_id>', methods=['GET', 'POST'])
@role_required('Admin')
def assign_task(lead_id):
    lead = leads_col.find_one({'_id': ObjectId(lead_id)})
    if not lead:
        flash('Lead not found.', 'danger')
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        dev_id = request.form.get('dev_id')
        instructions = request.form.get('instructions')
        
        task = {
            'lead_id': lead_id,
            'dev_id': dev_id,
            'instructions': instructions,
            'status': 'Assigned', # Assigned, Accepted, In Progress, Completed, Verified
            'remarks': '',
            'created_at': datetime.datetime.utcnow()
        }
        tasks_col.insert_one(task)
        
        # Update lead status and timeline
        leads_col.update_one({'_id': ObjectId(lead_id)}, {
            '$set': {'status': 'Assigned'},
            '$push': {'timeline': {
                'action': 'Task assigned to Developer',
                'by': 'Admin',
                'date': datetime.datetime.utcnow()
            }}
        })
        
        flash('Task assigned successfully.', 'success')
        return redirect(url_for('admin_dashboard'))

    devs = list(users_col.find({'role': 'Developer'}))
    return render_template('assign_task.html', lead=lead, devs=devs)

@app.route('/admin/verify_task/<task_id>', methods=['POST'])
@role_required('Admin')
def verify_task(task_id):
    task = tasks_col.find_one({'_id': ObjectId(task_id)})
    if task:
        tasks_col.update_one({'_id': ObjectId(task_id)}, {'$set': {'status': 'Verified'}})
        leads_col.update_one({'_id': ObjectId(task['lead_id'])}, {
            '$set': {'status': 'Verified'},
            '$push': {'timeline': {
                'action': 'Task Verified by Admin',
                'by': 'Admin',
                'date': datetime.datetime.utcnow()
            }}
        })
        flash('Task verified successfully.', 'success')
    return redirect(url_for('admin_dashboard'))

# ==============================
# Developer Routes
# ==============================
@app.route('/dev/dashboard')
@role_required('Developer')
def dev_dashboard():
    tasks = list(tasks_col.find({'dev_id': session['user_id']}).sort('created_at', -1))
    
    # Attach Lead info
    for task in tasks:
        lead = leads_col.find_one({'_id': ObjectId(task['lead_id'])})
        task['lead'] = lead
        
    return render_template('dev_dashboard.html', tasks=tasks)

@app.route('/dev/task/<task_id>', methods=['GET', 'POST'])
@role_required('Developer')
def task_details(task_id):
    task = tasks_col.find_one({'_id': ObjectId(task_id)})
    if not task or task['dev_id'] != session['user_id']:
        flash('Task not found or access denied.', 'danger')
        return redirect(url_for('dev_dashboard'))
        
    lead = leads_col.find_one({'_id': ObjectId(task['lead_id'])})
    
    if request.method == 'POST':
        new_status = request.form.get('status')
        remarks = request.form.get('remarks')
        deployed_link = request.form.get('deployed_link')
        
        tasks_col.update_one({'_id': ObjectId(task_id)}, {'$set': {
            'status': new_status,
            'remarks': remarks,
            'deployed_link': deployed_link
        }})
        
        # If task is completed, update lead as well
        new_lead_status = lead['status']
        if new_status == 'Completed':
            new_lead_status = 'Completed'
        elif new_status in ['Accepted', 'In Progress']:
            new_lead_status = 'In Progress'
            
        leads_col.update_one({'_id': ObjectId(task['lead_id'])}, {
            '$set': {'status': new_lead_status},
            '$push': {'timeline': {
                'action': f'Developer updated task status to: {new_status}',
                'by': session['name'],
                'date': datetime.datetime.utcnow()
            }}
        })
            
        flash('Task updated successfully.', 'success')
        return redirect(url_for('dev_dashboard'))
        
    return render_template('task_details.html', task=task, lead=lead)

# ==============================
# Notifications Routes
# ==============================
@app.route('/notifications', methods=['GET', 'POST'])
@login_required
def notifications():
    user_id = session['user_id']
    role = session['role']
    
    if request.method == 'POST':
        content = request.form.get('content')
        receiver_id = request.form.get('receiver_id', 'Admin') # Default to Admin if not specified
        
        if content:
            msg = {
                'sender_id': user_id,
                'sender_name': session['name'],
                'sender_role': role,
                'receiver_id': receiver_id,
                'content': content,
                'timestamp': datetime.datetime.utcnow(),
                'is_read': False
            }
            notifications_col.insert_one(msg)
            
            if role == 'Admin':
                flash('Reply sent successfully.', 'success')
            else:
                flash('Notification sent to Admin successfully.', 'success')
                
        return redirect(url_for('notifications'))
        
    # GET request
    if role == 'Admin':
        # Admin views all notifications sent to Admin (or missing receiver_id for backward compatibility)
        all_notifications = list(notifications_col.find({
            '$or': [{'receiver_id': 'Admin'}, {'receiver_id': {'$exists': False}}]
        }).sort('timestamp', -1))
        # Mark as read when admin views
        notifications_col.update_many({
            '$or': [{'receiver_id': 'Admin'}, {'receiver_id': {'$exists': False}}],
            'is_read': False
        }, {'$set': {'is_read': True}})
        return render_template('notifications.html', notifications=all_notifications)
    else:
        # BDE / Dev views received and sent
        sent_notifications = list(notifications_col.find({'sender_id': user_id}).sort('timestamp', -1))
        received_notifications = list(notifications_col.find({'receiver_id': user_id}).sort('timestamp', -1))
        
        # Mark received as read
        notifications_col.update_many({'receiver_id': user_id, 'is_read': False}, {'$set': {'is_read': True}})
        
        return render_template('notifications.html', sent_notifications=sent_notifications, received_notifications=received_notifications)

if __name__ == '__main__':
    app.run(host='0.0.0.0',debug=True, port=5000)
