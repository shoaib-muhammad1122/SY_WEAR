import os
from urllib.parse import quote_plus
from flask import Flask, render_template, redirect, url_for, request, session, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, User, Jacket, Order

APP_SECRET = os.environ.get('APP_SECRET', 'dev-' + os.urandom(16).hex())
WHATSAPP_NUMBER = '00923418148163'  # Contact only (Phase 1)

app = Flask(__name__)
app.config['SECRET_KEY'] = APP_SECRET
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --------- Helpers ---------
def seed_data():
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
    if Jacket.query.count() == 0:
        sample = [
            dict(name='Winter Xtreme', price=3999, sizes='M,L,XL', description='Heavy-duty down jacket',
                 image_url='https://picsum.photos/seed/winterxtreme/600/400'),
            dict(name='Urban Heat', price=2999, sizes='S,M,L', description='Lightweight warm casual jacket',
                 image_url='https://picsum.photos/seed/urbanheat/600/400'),
            dict(name='NightStorm', price=3499, sizes='M,L', description='Black bomber for stylish winter',
                 image_url='https://picsum.photos/seed/nightstorm/600/400'),
        ]
        for item in sample:
            db.session.add(Jacket(**item))
    db.session.commit()

def require_admin():
    return current_user.is_authenticated and current_user.role == 'admin'

# --------- Routes ---------
@app.route('/')
def index():
    products = Jacket.query.order_by(Jacket.id.desc()).all()
    return render_template('index.html', products=products)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash('Logged in successfully.', 'success')
            next_url = request.args.get('next')
            if user.role == 'admin':
                return redirect(next_url or url_for('admin_dashboard'))
            return redirect(next_url or url_for('index'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'warning')
        else:
            user = User(username=username, role='client')
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash('Account created. Please log in.', 'success')
            return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/logout')
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/product/<int:pid>')
def product_detail(pid):
    p = Jacket.query.get_or_404(pid)
    return render_template('product_detail.html', p=p)

@app.route('/cart')
def cart():
    cart = session.get('cart', [])
    items = []
    total = 0
    for c in cart:
        p = Jacket.query.get(c['id'])
        if p:
            line_total = p.price * c['qty']
            total += line_total
            items.append({'product': p, 'size': c['size'], 'qty': c['qty'], 'line_total': line_total})
    return render_template('cart.html', items=items, total=total)

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    pid = int(request.form['product_id'])
    size = request.form['size']
    qty = int(request.form.get('qty', 1))
    cart = session.get('cart', [])
    # merge if same product+size
    for c in cart:
        if c['id'] == pid and c['size'] == size:
            c['qty'] += qty
            break
    else:
        cart.append({'id': pid, 'size': size, 'qty': qty})
    session['cart'] = cart
    flash('Added to cart.', 'success')
    return redirect(url_for('cart'))

@app.route('/update_cart', methods=['POST'])
def update_cart():
    idx = int(request.form['idx'])
    action = request.form['action']
    cart = session.get('cart', [])
    if 0 <= idx < len(cart):
        if action == 'inc':
            cart[idx]['qty'] += 1
        elif action == 'dec':
            cart[idx]['qty'] = max(1, cart[idx]['qty'] - 1)
        elif action == 'del':
            cart.pop(idx)
    session['cart'] = cart
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    cart = session.get('cart', [])
    if request.method == 'POST':
        name = request.form['name'].strip()
        phone = request.form['phone'].strip()
        address = request.form['address'].strip()
        # Save each line as an order record (no payment capture; contact via WA)
        for c in cart:
            order = Order(customer_name=name, phone=phone, address=address,
                          jacket_id=c['id'], size=c['size'])
            db.session.add(order)
        db.session.commit()

        # Build WhatsApp message for the first line item for convenience
        if cart:
            first = cart[0]
            p = Jacket.query.get(first['id'])
            message = f"Hi SY Wear, I want to order {p.name}, Size {first['size']}, Name: {name}, Address: {address}, Contact: {phone}"
        else:
            message = f"Hi SY Wear, I placed an order. Name: {name}, Address: {address}, Contact: {phone}"

        session['cart'] = []  # empty cart after "placing"
        wa_link = f"https://wa.me/{WHATSAPP_NUMBER}?text={quote_plus(message)}"
        return redirect(wa_link)
    # GET
    items = []
    total = 0
    for idx, c in enumerate(cart):
        p = Jacket.query.get(c['id'])
        if p:
            line_total = p.price * c['qty']
            total += line_total
            items.append({'idx': idx, 'product': p, 'size': c['size'], 'qty': c['qty'], 'line_total': line_total})
    return render_template('checkout.html', items=items, total=total)

# ---------- Admin ----------
@app.route('/admin')
@login_required
def admin_dashboard():
    if not require_admin():
        flash('Admin access required.', 'danger')
        return redirect(url_for('index'))
    products = Jacket.query.order_by(Jacket.id.desc()).all()
    orders = Order.query.order_by(Order.id.desc()).all()
    return render_template('admin_dashboard.html', products=products, orders=orders)

@app.route('/admin/product/new', methods=['GET', 'POST'])
@login_required
def product_new():
    if not require_admin():
        flash('Admin access required.', 'danger')
        return redirect(url_for('index'))
    if request.method == 'POST':
        name = request.form['name']
        price = int(request.form['price'])
        sizes = request.form['sizes']
        description = request.form['description']
        image_url = request.form['image_url']
        db.session.add(Jacket(name=name, price=price, sizes=sizes, description=description, image_url=image_url))
        db.session.commit()
        flash('Product created.', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('product_form.html', product=None)

@app.route('/admin/product/<int:pid>/edit', methods=['GET', 'POST'])
@login_required
def product_edit(pid):
    if not require_admin():
        flash('Admin access required.', 'danger')
        return redirect(url_for('index'))
    product = Jacket.query.get_or_404(pid)
    if request.method == 'POST':
        product.name = request.form['name']
        product.price = int(request.form['price'])
        product.sizes = request.form['sizes']
        product.description = request.form['description']
        product.image_url = request.form['image_url']
        db.session.commit()
        flash('Product updated.', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('product_form.html', product=product)

@app.route('/admin/product/<int:pid>/delete', methods=['POST'])
@login_required
def product_delete(pid):
    if not require_admin():
        flash('Admin access required.', 'danger')
        return redirect(url_for('index'))
    product = Jacket.query.get_or_404(pid)
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted.', 'info')
    return redirect(url_for('admin_dashboard'))

# --------- App startup ---------

# --------- App startup (Flask 3.x safe) ---------
def init_db():
    with app.app_context():
        db.create_all()
        seed_data()

# Initialize immediately so it works with both `python app.py` and `flask run`
init_db()
if __name__ == '__main__':
    app.run(debug=True)
