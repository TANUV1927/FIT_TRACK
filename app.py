import os
from datetime import date, datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app=Flask(__name__)
app.config["SECRET_KEY"]=os.environ.get("SECRET_KEY","change-this-secret-before-deploying")
db_url=os.environ.get("DATABASE_URL","sqlite:///fittrack.db")
if db_url.startswith("postgres://"): db_url=db_url.replace("postgres://","postgresql://",1)
app.config["SQLALCHEMY_DATABASE_URI"]=db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"]=False
db=SQLAlchemy(app)

class User(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),nullable=False)
    email=db.Column(db.String(180),unique=True,nullable=False)
    password=db.Column(db.String(255),nullable=False)
    goal=db.Column(db.Integer,default=60)
    activities=db.relationship("Activity",backref="user",cascade="all, delete-orphan")

class Activity(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False)
    kind=db.Column(db.String(20),nullable=False)
    duration=db.Column(db.Integer,nullable=False)
    distance=db.Column(db.Float,default=0)
    calories=db.Column(db.Integer,default=0)
    activity_date=db.Column(db.Date,default=date.today)
    notes=db.Column(db.String(500),default="")

RATES={"Walking":4,"Running":10,"Cycling":7}
def current_user():
    uid=session.get("uid")
    return db.session.get(User,uid) if uid else None
def login_required(fn):
    @wraps(fn)
    def wrapper(*a,**kw):
        if not current_user():
            flash("Please sign in to continue.","warning")
            return redirect(url_for("login"))
        return fn(*a,**kw)
    return wrapper
@app.route("/")
def index():
    return redirect(url_for("dashboard") if current_user() else url_for("login"))
@app.route("/register",methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form.get("name","").strip()
        email=request.form.get("email","").strip().lower()
        password=request.form.get("password","")
        if not name or not email or len(password)<8:
            flash("Enter your name, a valid email and a password of at least 8 characters.","danger")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists.","danger")
        else:
            u=User(name=name,email=email,password=generate_password_hash(password))
            db.session.add(u);db.session.commit();session["uid"]=u.id
            flash("Welcome to FitTrack! Your account is ready.","success")
            return redirect(url_for("dashboard"))
    return render_template("auth.html",mode="register")
@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=User.query.filter_by(email=request.form.get("email","").strip().lower()).first()
        if u and check_password_hash(u.password,request.form.get("password","")):
            session.clear();session["uid"]=u.id
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.","danger")
    return render_template("auth.html",mode="login")
@app.route("/logout")
def logout():
    session.clear();return redirect(url_for("login"))
@app.route("/dashboard")
@login_required
def dashboard():
    u=current_user();today=date.today()
    today_rows=Activity.query.filter_by(user_id=u.id,activity_date=today).order_by(Activity.id.desc()).all()
    start=today-timedelta(days=today.weekday());end=start+timedelta(days=6)
    week=Activity.query.filter(Activity.user_id==u.id,Activity.activity_date>=start,Activity.activity_date<=end).all()
    def sums(rows):
        return {"minutes":sum(x.duration for x in rows),"calories":sum(x.calories for x in rows),
                "distance":round(sum(x.distance for x in rows),1)}
    daily=sums(today_rows);weekly=sums(week)
    chart=[]
    for i in range(7):
        d=start+timedelta(days=i)
        chart.append({"label":d.strftime("%a"),"minutes":sum(x.duration for x in week if x.activity_date==d)})
    return render_template("dashboard.html",u=u,today=today,daily=daily,weekly=weekly,
                           today_rows=today_rows,chart=chart,goal_pct=min(100,round(daily["minutes"]/max(1,u.goal)*100)))
@app.route("/activity",methods=["GET","POST"])
@login_required
def activity():
    if request.method=="POST":
        try:
            kind=request.form["kind"];duration=int(request.form["duration"])
            distance=float(request.form.get("distance") or 0)
            d=date.fromisoformat(request.form["activity_date"])
            if kind not in RATES or not 1<=duration<=1440 or not 0<=distance<=1000 or d>date.today():
                raise ValueError()
            db.session.add(Activity(user_id=current_user().id,kind=kind,duration=duration,distance=distance,
                calories=round(duration*RATES[kind]),activity_date=d,notes=request.form.get("notes","")[:500]))
            db.session.commit();flash("Activity saved successfully!","success")
            return redirect(url_for("dashboard"))
        except (ValueError,KeyError):
            flash("Please check the activity details and try again.","danger")
    return render_template("activity.html",today=date.today().isoformat())
@app.route("/history")
@login_required
def history():
    q=Activity.query.filter_by(user_id=current_user().id)
    kind=request.args.get("kind","")
    if kind in RATES:q=q.filter_by(kind=kind)
    return render_template("history.html",rows=q.order_by(Activity.activity_date.desc(),Activity.id.desc()).all(),kind=kind)
@app.route("/activity/<int:aid>/delete",methods=["POST"])
@login_required
def delete_activity(aid):
    row=Activity.query.filter_by(id=aid,user_id=current_user().id).first_or_404()
    db.session.delete(row);db.session.commit();flash("Activity deleted.","success")
    return redirect(url_for("history"))
@app.route("/goals",methods=["GET","POST"])
@login_required
def goals():
    u=current_user()
    if request.method=="POST":
        try:
            goal=int(request.form["goal"])
            if not 1<=goal<=1440:raise ValueError()
            u.goal=goal;db.session.commit();flash("Daily goal updated.","success")
        except ValueError:flash("Enter a goal between 1 and 1440 minutes.","danger")
        return redirect(url_for("goals"))
    return render_template("goals.html",u=u)
with app.app_context(): db.create_all()
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)),debug=False)
