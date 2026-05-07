from flask import Flask, render_template, request, jsonify
import sqlite3
import requests

app = Flask(__name__)

ORS_API_KEY = "H6mDT9LowW6lOZIXRRBhwjCzcQ1iX2sNXVS2I6ZP"  # put your key here

def db():
    return sqlite3.connect("database.db")

# INIT DATABASE
def init_db():
    conn = db()
    cur = conn.cursor()

    cur.execute("""CREATE TABLE IF NOT EXISTS donors(
        id INTEGER PRIMARY KEY,
        name TEXT,
        blood TEXT,
        lat REAL,
        lng REAL,
        phone TEXT,
        last_donation INTEGER
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS bloodbanks(
        id INTEGER PRIMARY KEY,
        name TEXT,
        location TEXT,
        blood TEXT,
        units INTEGER,
        lat REAL,
        lng REAL
    )""")

    # Karnataka realistic data
    cur.execute("INSERT OR IGNORE INTO bloodbanks VALUES (1,'Hebbal Blood Bank','Hebbal','O+',5,13.0358,77.5970)")
    cur.execute("INSERT OR IGNORE INTO bloodbanks VALUES (2,'Indiranagar Blood Center','Indiranagar','A+',12,12.9719,77.6412)")
    cur.execute("INSERT OR IGNORE INTO bloodbanks VALUES (3,'Whitefield Hospital Bank','Whitefield','B+',3,12.9698,77.7499)")
    cur.execute("INSERT OR IGNORE INTO bloodbanks VALUES (4,'Victoria Hospital','Majestic','O-',2,12.9635,77.5730)")

    conn.commit()
    conn.close()

init_db()

# AI scoring
def ai_score(distance, last_donation):
    score = 100 - distance * 8
    if last_donation > 60:
        score += 40
    elif last_donation > 30:
        score += 20
    return score

# distance
def get_distance(lat1, lng1, lat2, lng2):
    url = "https://api.openrouteservice.org/v2/directions/driving-car"

    headers = {
        "Authorization": ORS_API_KEY,
        "Content-Type": "application/json"
    }

    body = {
        "coordinates": [[float(lng1), float(lat1)], [float(lng2), float(lat2)]]
    }

    res = requests.post(url, json=body, headers=headers).json()

    dist = res['routes'][0]['summary']['distance'] / 1000
    time = res['routes'][0]['summary']['duration'] / 60

    return round(dist,2), round(time,2)

@app.route('/')
def home():
    return render_template("index.html")

@app.route('/dashboard')
def dashboard():
    return render_template("dashboard.html")

@app.route('/donor', methods=['GET','POST'])
def donor():
    if request.method == 'POST':
        data = (
            request.form['name'],
            request.form['blood'],
            request.form['lat'],
            request.form['lng'],
            request.form['phone'],
            request.form['last_donation']
        )

        conn = db()
        conn.execute("INSERT INTO donors(name,blood,lat,lng,phone,last_donation) VALUES (?,?,?,?,?,?)", data)
        conn.commit()
        conn.close()

        return "Donor Registered ❤️"

    return render_template("donor.html")

@app.route('/find', methods=['POST'])
def find():
    blood = request.form['blood']
    user_lat = request.form['lat']
    user_lng = request.form['lng']

    conn = db()
    donors = conn.execute("SELECT * FROM donors WHERE blood=?", (blood,)).fetchall()
    conn.close()

    result = []

    for d in donors:
        dist, time = get_distance(user_lat, user_lng, d[3], d[4])
        score = ai_score(dist, int(d[6]))

        result.append({
            "name": d[1],
            "phone": d[5],
            "distance": dist,
            "time": time,
            "score": score,
            "lat": d[3],
            "lng": d[4]
        })

    result.sort(key=lambda x: x['score'], reverse=True)

    return jsonify(result)

@app.route('/banks', methods=['POST'])
def banks():
    blood = request.form['blood']

    conn = db()
    data = conn.execute("SELECT * FROM bloodbanks WHERE blood=?", (blood,)).fetchall()
    conn.close()

    result = []

    for b in data:
        alert = "LOW" if b[4] < 5 else "OK"

        result.append({
            "name": b[1],
            "location": b[2],
            "units": b[4],
            "lat": b[5],
            "lng": b[6],
            "alert": alert
        })

    return jsonify(result)

if __name__ == "__main__":
    app.run(debug=True)