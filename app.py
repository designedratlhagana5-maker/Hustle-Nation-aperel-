import os, re, secrets
from datetime import datetime, timedelta
from urllib.parse import quote
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'change-this-local-secret-before-deploying')
uri = os.getenv('DATABASE_URL', 'sqlite:///hustle_nation.db')
if uri.startswith('postgres://'): uri = uri.replace('postgres://', 'postgresql+psycopg://', 1)
elif uri.startswith('postgresql://'): uri = uri.replace('postgresql://', 'postgresql+psycopg://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = uri
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 80 * 1024 * 1024
app.config['WHATSAPP_HELP_NUMBER'] = os.getenv('WHATSAPP_HELP_NUMBER', '27698881104')
app.config['WHATSAPP_SUPPORT_NUMBER'] = os.getenv('WHATSAPP_SUPPORT_NUMBER', '27798462966')
db = SQLAlchemy(app)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(140), nullable=False)
    design = db.Column(db.String(100), default='Hustle Nation')
    category = db.Column(db.String(80), default='Hoodies')
    price = db.Column(db.Integer, nullable=False)
    image = db.Column(db.String(255), default='')
    description = db.Column(db.Text, default='Made for the movement.')
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Setting(db.Model):
    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.Text, default='')

class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    phone = db.Column(db.String(30), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_phone = db.Column(db.String(30), nullable=False)
    items = db.Column(db.Text, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    paxi_store = db.Column(db.String(180), default='')
    tracking_code = db.Column(db.String(100), default='')
    status = db.Column(db.String(40), default='Order received')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

DEFAULTS = {
 'maintenance':'off', 'coming_soon':'off', 'special_title':'', 'special_text':'',
 'discount_percent':'0', 'video_url':'', 'logo':'logo.png',
 'terms':'Orders are subject to stock availability. Prices are shown in South African rand (ZAR). An order request is not accepted until Hustle Nation confirms stock, the final amount, payment arrangements and delivery details. Any delivery fee and estimated delivery period will be confirmed before dispatch. Returns, exchanges, refunds and remedies are handled in accordance with applicable South African consumer law, including the Consumer Protection Act 68 of 2008; nothing in these terms limits statutory consumer rights. Customers should contact us promptly if an item is incorrect, damaged or defective. Customer contact details and order information are used to process orders, provide support and arrange delivery in accordance with applicable privacy law, including POPIA. We do not store bank card details on this website. Never send card PINs, passwords or banking one-time passwords to us. By submitting an order request, you acknowledge these terms.'
}
def setting(key):
    row = db.session.get(Setting, key)
    return row.value if row else DEFAULTS.get(key, '')
def set_setting(key, value):
    row = db.session.get(Setting, key)
    if not row: row = Setting(key=key); db.session.add(row)
    row.value = str(value)
def is_staff(): return session.get('role') in ('admin','creator')
def is_creator(): return session.get('role') == 'creator'
def money(n): return f'R{int(n):,}'
def safe_int(value, default=0):
    try: return int(value)
    except (TypeError, ValueError): return default
app.jinja_env.globals.update(setting=setting, money=money, is_staff=is_staff, is_creator=is_creator)

PRICE_SEED = {
'Mind Full of Money Design': {'Hoodies':350,'Sweatshirts':300,'T-Shirts':300,'Sweatpants':200,'Panel Caps':130},
'Young Money Design': {'Hoodies':350,'Sweatshirts':300,'T-Shirts':200,'Sweatpants':200},
'Classic Design': {'Hoodies':350,'Sweatshirts':300,'T-Shirts':300,'Sweatpants':200,'Panel Caps':130},
'Boys Club and Girls Club Design': {'Hoodies':380,'Sweatshirts':350,'T-Shirts':250,'Sweatpants':220,'Girls Crop Tops':200},
'Newspaper Design': {'Hoodies':380,'Sweatshirts':350,'T-Shirts':250,'Sweatpants':220},
'Only Cure for the Struggle Design': {'Hoodies':380,'Sweatshirts':350,'T-Shirts':250,'Sweatpants':220},
'HN Design': {'Hooded':400,'Sweatshirts':350,'T-Shirts':250,'Sweatpants':220},
'Classic Edition Design': {'Hoodies':400,'Sweatshirts':350,'T-Shirts':250,'Sweatpants':220,'Panel Caps':150},
'Hustle Nation': {'Beanies':100,'Gloves':100,'School Bag':300},
'Mafia Tracksuits': {'Full Zip Mafia Top':500,'Mafia Pants':400,'Mafia Shorts':200,'2 Piece Mafia':900},
'2nd Edition Mafia': {'Mafia Top':550,'Mafia Trackpants':450,'Mafia Shorts':300,"2 Piece Mafia's":1000,'2 Piece Mafia Top and Shorts':600}
}
with app.app_context():
    db.create_all()
    for k,v in DEFAULTS.items():
        if not db.session.get(Setting,k): set_setting(k,v)
    if Product.query.count() == 0:
        for design, products in PRICE_SEED.items():
            for category, price in products.items():
                db.session.add(Product(name=f'{design} {category}', design=design, category=category, price=price,
                    description=f'{category} from the {design} collection. Contact us for available sizes and colours.'))
        db.session.commit()

def upload_file(field, allowed):
    f=request.files.get(field)
    if not f or not f.filename: return None
    ext=f.filename.rsplit('.',1)[-1].lower() if '.' in f.filename else ''
    if ext not in allowed: return None
    os.makedirs(app.static_folder+'/uploads', exist_ok=True)
    name=secrets.token_hex(8)+'.'+ext
    f.save(os.path.join(app.static_folder,'uploads',name))
    return 'uploads/'+name

@app.route('/health')
def health(): return {'status':'ok'}

@app.route('/')
def home():
    products=Product.query.filter_by(active=True).order_by(Product.created_at.desc()).all()
    if setting('maintenance')=='on' and not is_staff(): return render_template('maintenance.html')
    if setting('coming_soon')=='on' and not is_staff(): return render_template('coming_soon.html')
    return render_template('index.html', products=products, discount=max(0,min(80,safe_int(setting('discount_percent'),0))))

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        phone=re.sub(r'[^0-9+]','',request.form.get('phone',''))
        if len(re.sub(r'\D','',phone))<9: flash('Enter a valid WhatsApp number.'); return redirect(url_for('login'))
        session['pending_phone']=phone
        sid=os.getenv('TWILIO_ACCOUNT_SID'); token=os.getenv('TWILIO_AUTH_TOKEN'); verify=os.getenv('TWILIO_VERIFY_SERVICE_SID')
        if sid and token and verify:
            try:
                from twilio.rest import Client
                Client(sid,token).verify.v2.services(verify).verifications.create(to=phone, channel='whatsapp')
            except Exception as e:
                app.logger.exception('WhatsApp verification send failed'); flash('Could not send WhatsApp PIN. Check provider configuration and number format.'); return redirect(url_for('login'))
            session['pin_demo']=False
        else:
            if os.getenv('FLASK_DEBUG') != '1':
                session.pop('pending_phone',None)
                flash('WhatsApp PIN verification is not configured yet. Please contact the store for assistance.')
                return redirect(url_for('login'))
            pin=f'{secrets.randbelow(1000000):06d}'; session['local_pin']=pin; session['pin_demo']=True
            app.logger.warning('LOCAL TEST PIN for %s: %s (development only)',phone,pin)
            flash('Development mode: test PIN is shown below. Configure Twilio Verify to send real WhatsApp PINs.')
        return redirect(url_for('verify_pin'))
    return render_template('login.html')

@app.route('/verify', methods=['GET','POST'])
def verify_pin():
    phone=session.get('pending_phone')
    if not phone: return redirect(url_for('login'))
    if request.method=='POST':
        pin=request.form.get('pin','').strip()
        ok=False
        if session.get('pin_demo'): ok=secrets.compare_digest(pin,session.get('local_pin',''))
        else:
            try:
                from twilio.rest import Client
                result=Client(os.environ['TWILIO_ACCOUNT_SID'],os.environ['TWILIO_AUTH_TOKEN']).verify.v2.services(os.environ['TWILIO_VERIFY_SERVICE_SID']).verification_checks.create(to=phone, code=pin)
                ok=result.status=='approved'
            except Exception: app.logger.exception('WhatsApp PIN check failed')
        if ok:
            customer=Customer.query.filter_by(phone=phone).first()
            if not customer: db.session.add(Customer(phone=phone)); db.session.commit()
            session['customer_phone']=phone; session.pop('pending_phone',None); session.pop('local_pin',None); session.pop('pin_demo',None)
            flash('You are signed in.'); return redirect(url_for('home')+'#shop')
        flash('That PIN is incorrect or expired.')
    return render_template('verify.html', demo_pin=session.get('local_pin') if session.get('pin_demo') else None)

@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('home'))

@app.route('/checkout', methods=['POST'])
def checkout():
    payload=request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return jsonify(ok=False,error='Invalid shopping bag.'),400
    # Guest checkout is supported; WhatsApp PIN sign-in remains optional.
    if 'items' in payload:
        cart=payload.get('items') or {}
        phone=re.sub(r'[^0-9+]', '', str(payload.get('phone') or session.get('customer_phone','')))
    else:
        cart=payload
        phone=session.get('customer_phone','')
    digits=re.sub(r'\D','',phone or '')
    if len(digits)<9:
        return jsonify(ok=False,error='Enter a valid WhatsApp number to continue.'),400
    if not isinstance(cart, dict):
        return jsonify(ok=False,error='Invalid shopping bag.'),400
    items=[]; total=0
    for pid,qty in (cart or {}).items():
        try:
            p=db.session.get(Product,int(pid))
            q=max(1,min(20,safe_int(qty,1)))
        except (TypeError, ValueError):
            continue
        if p and p.active:
            price=int(p.price*(100-max(0,min(80,safe_int(setting('discount_percent'),0))))/100)
            items.append(f'{p.name} x{q} @ R{price}'); total+=price*q
    if not items: return jsonify(ok=False,error='Your cart is empty.'),400
    store=request.args.get('store','').strip()[:180]
    if not store: return jsonify(ok=False,error='Choose a PAXI Point before checkout.'),400
    order=Order(customer_phone=phone,items='; '.join(items),total=total,paxi_store=store)
    db.session.add(order); db.session.commit()
    session['customer_phone']=phone
    return jsonify(ok=True,order_id=order.id,total=money(total),message='Order received. We will contact you on WhatsApp to confirm stock, payment and delivery.')

@app.route('/paxi', methods=['GET','POST'])
def paxi():
    order=None; searched=False
    if request.method=='POST':
        code=request.form.get('tracking_code','').strip(); searched=True
        order=Order.query.filter_by(tracking_code=code).first() if code else None
        if order and order.customer_phone!=session.get('customer_phone') and not is_staff(): order=None
    return render_template('paxi.html', order=order, searched=searched)

@app.route('/admin', methods=['GET','POST'])
def admin():
    if session.get('role') not in ('admin','creator'): return redirect(url_for('staff_login'))
    if request.method=='POST':
        action=request.form.get('action')
        if action=='product':
            img=upload_file('image',{'png','jpg','jpeg','webp'}) or ''
            p=Product(name=request.form.get('name','').strip(),design=request.form.get('design','').strip(),category=request.form.get('category','').strip(),price=max(0,safe_int(request.form.get('price'),0)),description=request.form.get('description',''),image=img)
            if p.name: db.session.add(p); db.session.commit(); flash('Product added.')
        elif action=='delete':
            p=db.session.get(Product,safe_int(request.form.get('id'),0))
            if p: db.session.delete(p); db.session.commit(); flash('Product removed.')
        elif action=='edit':
            p=db.session.get(Product,safe_int(request.form.get('id'),0))
            if p:
                p.name=request.form.get('name',p.name).strip() or p.name
                p.design=request.form.get('design',p.design).strip()
                p.category=request.form.get('category',p.category).strip()
                p.price=max(0,safe_int(request.form.get('price'),p.price)); p.active=request.form.get('active')=='on'
                img=upload_file('image',{'png','jpg','jpeg','webp'})
                if img: p.image=img
                db.session.commit(); flash('Product updated.')
        elif action=='campaign':
            set_setting('special_title',request.form.get('special_title','')); set_setting('special_text',request.form.get('special_text',''))
            set_setting('discount_percent',str(max(0,min(80,safe_int(request.form.get('discount_percent'),0)))))
            vid=upload_file('video',{'mp4','webm','mov'})
            set_setting('video_url',vid or request.form.get('video_url','').strip()); db.session.commit(); flash('Store promotions saved.')
        elif action=='logo':
            logo=upload_file('logo',{'png','jpg','jpeg','webp'})
            if logo: set_setting('logo',logo); db.session.commit(); flash('Logo updated.')
        elif action=='order_update':
            order=db.session.get(Order,safe_int(request.form.get('id'),0))
            if order:
                order.status=request.form.get('status','Order received')[:40]
                order.tracking_code=request.form.get('tracking_code','').strip()[:100]
                db.session.commit(); flash('Order and delivery details updated.')
        return redirect(url_for('admin'))
    return render_template('admin.html',products=Product.query.order_by(Product.id.desc()).all(),orders=Order.query.order_by(Order.id.desc()).limit(30).all())

@app.route('/staff-login',methods=['GET','POST'])
def staff_login():
    if request.method=='POST':
        user=request.form.get('username',''); password=request.form.get('password','')
        for role in ('admin','creator'):
            expected_user=os.getenv(role.upper()+'_USERNAME',role)
            expected_pass=os.getenv(role.upper()+'_PASSWORD','')
            if user==expected_user and expected_pass and secrets.compare_digest(password,expected_pass):
                session['role']=role; return redirect(url_for('creator') if role=='creator' else url_for('admin'))
        flash('Login failed. Set ADMIN_PASSWORD and CREATOR_PASSWORD in Render environment variables.')
    return render_template('staff_login.html')

@app.route('/creator',methods=['GET','POST'])
def creator():
    if not is_creator(): return redirect(url_for('staff_login'))
    if request.method=='POST':
        set_setting('maintenance','on' if request.form.get('maintenance')=='on' else 'off')
        set_setting('coming_soon','on' if request.form.get('coming_soon')=='on' else 'off')
        set_setting('terms',request.form.get('terms',''))
        db.session.commit(); flash('Creator settings saved.'); return redirect(url_for('creator'))
    return render_template('creator.html',orders=Order.query.order_by(Order.id.desc()).limit(50).all())

@app.route('/staff-logout')
def staff_logout():
    session.pop('role', None)
    return redirect(url_for('home'))

@app.route('/terms')
def terms(): return render_template('terms.html')
@app.route('/order-status/<int:order_id>')
def order_status(order_id):
    o=db.session.get(Order,order_id)
    if not o or (o.customer_phone!=session.get('customer_phone') and not is_staff()): return 'Not found',404
    return render_template('order_status.html',order=o)

if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.getenv('PORT',5000)),debug=os.getenv('FLASK_DEBUG')=='1')
