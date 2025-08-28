from flask import Flask, render_template, request, redirect, url_for, session, flash
from models import db, bcrypt, User
import requests, os
from datetime import datetime

app = Flask(__name__)
app.secret_key = "f3b5199465b608563e82c86ed3a5bbe6"

# SQLAlchemy MySQL connection (adjust as needed)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/weather_app'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
bcrypt.init_app(app)

# Initialize database tables
with app.app_context():
    db.create_all()
API_KEY = os.getenv("OPENWEATHER_API_KEY") or "f3b5199465b608563e82c86ed3a5bbe6"
BASE_URL = "http://api.openweathermap.org/data/2.5/weather"


@app.route('/', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    weather_data = None
    forecast_data = []
    error = None

    if request.method == 'POST':
        city = request.form.get('city')
        lat = request.form.get('lat')
        lon = request.form.get('lon')

        params = {"appid": API_KEY, "units": "metric"}

        if city:
            params["q"] = city
        elif lat and lon:
            params["lat"] = lat
            params["lon"] = lon
        else:
            error = "No city or coordinates provided."

        if not error:
            try:
                res_current = requests.get("http://api.openweathermap.org/data/2.5/weather", params=params)
                res_forecast = requests.get("http://api.openweathermap.org/data/2.5/forecast", params=params)

                if res_current.ok and res_forecast.ok:
                    current = res_current.json()
                    forecast = res_forecast.json()

                    weather_data = {
                        "city": current["name"],
                        "country": current["sys"].get("country"),
                        "temp": round(current["main"]["temp"]),
                        "desc": current["weather"][0]["description"].capitalize(),
                        "icon": current["weather"][0]["icon"],
                        "humidity": current["main"]["humidity"],
                        "pressure": current["main"]["pressure"],
                        "wind_speed": current["wind"]["speed"],
                        "sunrise": datetime.fromtimestamp(current["sys"]["sunrise"]).strftime("%H:%M"),
                        "sunset": datetime.fromtimestamp(current["sys"]["sunset"]).strftime("%H:%M")
                    }

                    # Process forecast
                    daily = {}
                    for item in forecast["list"]:
                        date = item["dt_txt"].split()[0]
                        day = daily.setdefault(date, {"temps": [], "icons": [], "descs": []})
                        day["temps"].append(item["main"]["temp"])
                        day["icons"].append(item["weather"][0]["icon"])
                        day["descs"].append(item["weather"][0]["description"])

                    for date, data in list(daily.items())[:5]:
                        forecast_data.append({
                            "date": datetime.strptime(date, "%Y-%m-%d").strftime("%a %d %b"),
                            "avg_temp": round(sum(data["temps"]) / len(data["temps"])),
                            "icon": max(set(data["icons"]), key=data["icons"].count),
                            "desc": max(set(data["descs"]), key=data["descs"].count).capitalize()
                        })
                else:
                    error = "Weather data not found."
            except Exception as e:
                error = f"An error occurred: {e}"

    return render_template("index.html", weather=weather_data, forecast=forecast_data,
                           error=error, current_year=datetime.now().year)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if User.query.filter_by(username=username).first():
            flash("Username already taken", "danger")
        else:
            hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
            user = User(username=username, password=hashed_pw)
            db.session.add(user)
            db.session.commit()
            flash("Registered successfully!", "success")
            return redirect(url_for('login'))

    return render_template("register.html")

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password_input = request.form['password']

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password_input):
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials", "danger")

    return render_template("login.html")

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)