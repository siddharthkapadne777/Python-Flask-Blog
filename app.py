from datetime import datetime
from flask import Flask, render_template, request, session, redirect
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from flask_mail import Mail
import json
import os
import math

with open('config.json', 'r') as c:
    parameters = json.load(c)["parameters"]

app = Flask(__name__)
app.secret_key = 'super-secret-key'
app.config['UPLOAD_FOLDER'] = parameters['upload_location']

app.config.update(
    MAIL_SERVER = 'smtp.gmail.com',
    MAIL_PORT = '465',
    MAIL_USE_SSL = True,
    MAIL_USERNAME = parameters['gmail_user'],
    MAIL_PASSWORD = parameters['gmail_password']
)
mail = Mail(app)
app.config['SQLALCHEMY_DATABASE_URI'] = parameters['local_uri'] if parameters['local_server'] else parameters['production_uri']

db = SQLAlchemy(app)

class Contacts(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(20), nullable=False)
    phone_number = db.Column(db.String(12), nullable=False)
    message = db.Column(db.String(120), nullable=False)
    date = db.Column(db.String(12), nullable=False)

class Posts(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(80), nullable=False)
    tagline = db.Column(db.String(120), nullable=False)
    slug = db.Column(db.String(21), nullable=False)
    content = db.Column(db.String(120), nullable=False)
    date = db.Column(db.String(12), nullable=False)
    img_file = db.Column(db.String(12), nullable=False)

@app.route('/')
def home():
    posts = Posts.query.filter_by().all()
    last = math.ceil(len(posts)/int(parameters['no_of_posts']))
    # [0:parameters['no_of_posts']]
    page = request.args.get('page')
    
    if (not str(page).isnumeric()):
        page = 1
        
    page = int(page)
    posts = posts[(page-1)*int(parameters['no_of_posts']):(page-1)*int(parameters['no_of_posts'])+int(parameters['no_of_posts'])]
    if page == 1:
        prev = "#"
        next = "/?page="+ str(page+1)
    elif page == last:
        prev = "/?page="+ str(page-1)
        next = "#"
    else:
        prev = "/?page="+ str(page-1)
        next = "/?page="+ str(page+1)
        
    return render_template('index.html', parameters=parameters, posts = posts, prev = prev, next = next)

@app.route('/about')
def about():
    return render_template('about.html', parameters=parameters)

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if ('user' in session and session['user'] == parameters['admin_user']):
            posts = Posts.query.all()
            return render_template('dashboard.html', parameters = parameters, posts = posts)
    
    if request.method == 'POST':
        username = request.form.get('user-name')
        password = request.form.get('password')
        if(username == parameters['admin_user'] and password == parameters['admin_password']):
            # set the session variables
            session['user'] = username
            posts = Posts.query.all()
            return render_template('dashboard.html', parameters = parameters, posts = posts)
            
    return render_template('login.html', parameters = parameters)

@app.route('/edit/<string:id>', methods = ['GET', 'POST'])
def edit(id):
    if ('user' in session and session['user'] == parameters['admin_user']):
        if request.method == 'POST':
            title = request.form.get('title')
            tagline = request.form.get('tagline')
            slug = request.form.get('slug')
            content = request.form.get('content')
            img_file = request.form.get('img_file')

            if id == '0':
                post = Posts(title = title, slug = slug, content = content, tagline = tagline, img_file = img_file, date = datetime.now())
                db.session.add(post)
                db.session.commit()
                # Redirect to edit the newly created post
                return redirect('/edit/'+str(post.id))
            else:
                post = Posts.query.filter_by(id = id).first()
                post.title = title
                post.slug = slug
                post.content = content
                post.tagline = tagline
                post.img_file = img_file
                post.date = datetime.now()
                db.session.commit()
                return redirect('/edit/'+id)
        
        # For new post (id='0'), create an empty post object with id=0
        if id == '0':
            post = Posts(id=0, title='', slug='', content='', tagline='', img_file='', date='')
        else:
            post = Posts.query.filter_by(id=id).first()
        
        return render_template('edit.html', parameters = parameters, post = post)

@app.route('/delete/<string:id>', methods = ['GET', 'POST'])
def delete(id):
    if ('user' in session and session['user'] == parameters['admin_user']):
        post = Posts.query.filter_by(id=id).first()
        db.session.delete(post)
        db.session.commit()
    return redirect('/dashboard')

@app.route('/post/<string:post_slug>', methods=['GET'])
def post_route(post_slug):
    post = Posts.query.filter_by(slug=post_slug).first()
    return render_template('post.html', parameters=parameters, post=post)

@app.route("/uploader", methods=['GET', 'POST'])
def uploader():
    if ('user' in session and session['user'] == parameters['admin_user']):
        if (request.method == 'POST'):
            f = request.files['file']
            f.save(os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(f.filename)))
            return "Uploaded Successfully"

@app.route('/logout')
def logout():
    session.pop('user')
    return redirect('/dashboard')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if(request.method == 'POST'):
        '''Add entry to the database'''
        name = request.form.get('name')        
        email = request.form.get('email')
        phone_number = request.form.get('phone_number')
        message = request.form.get('message')
        entry = Contacts(name=name, email=email, phone_number=phone_number, message=message, date=datetime.now())
        db.session.add(entry)
        db.session.commit()
        mail.send_message('New message from ' + name,
                          sender=email,
                          recipients=[parameters['gmail_user']],
                          body=message + "\n" + phone_number
                          )
    return render_template('contact.html', parameters=parameters)

app.run(debug=True)
