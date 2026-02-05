from flask import Blueprint, render_template, redirect, url_for, request, session, jsonify
from functools import wraps
from aws import aws_manager

admin_bp = Blueprint('admin', __name__)

# Admin credentials (in production, use proper authentication)
ADMIN_CREDENTIALS = {
    'username': 'admin',
    'password': 'admin123'  # Change this in production
}

def admin_login_required(f):
    """Decorator for routes that require admin authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_username' not in session:
            return redirect(url_for('admin.admin_login'))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == ADMIN_CREDENTIALS['username'] and password == ADMIN_CREDENTIALS['password']:
            session['admin_username'] = username
            return redirect(url_for('admin.admin_dashboard'))
        else:
            return render_template('admin_login.html', error='Invalid admin credentials')
    
    return render_template('admin_login.html')

@admin_bp.route('/admin/dashboard')
@admin_login_required
def admin_dashboard():
    try:
        # Get all users from DynamoDB
        all_users = aws_manager.dynamodb.get_all_users()
        
        # Prepare user activity data
        users_data = []
        for user in all_users:
            username = user.get('username')
            transactions = aws_manager.dynamodb.get_transactions(username) or []
            portfolio = aws_manager.dynamodb.get_portfolio(username) or {}
            
            users_data.append({
                'username': username,
                'balance': user.get('balance', 0),
                'transaction_count': len(transactions),
                'portfolio_size': len(portfolio),
                'created_at': user.get('created_at', 'N/A')
            })
        
        return render_template('admin_dashboard.html', users=users_data)
    except Exception as e:
        return render_template('admin_dashboard.html', error='Error loading user data', users=[])

@admin_bp.route('/admin/delete_user/<username>', methods=['POST'])
@admin_login_required
def delete_user(username):
    try:
        # Delete user from DynamoDB
        aws_manager.dynamodb.delete_user(username)
        return jsonify({'success': True, 'message': f'User {username} deleted successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/admin/logout')
def admin_logout():
    session.pop('admin_username', None)
    return redirect(url_for('admin.admin_login'))
