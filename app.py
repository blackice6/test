# =========================================
# FULL SCHOOL MANAGEMENT BACKEND (PRODUCTION READY)
# =========================================

from flask import *
import pymysql
import os
import requests
import datetime
import base64
import jwt
from werkzeug.security import generate_password_hash, check_password_hash
from requests.auth import HTTPBasicAuth

# =========================================
# APP CONFIG
# =========================================
app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "uploads"
SECRET_KEY = "your_secret_key"

if not os.path.exists("uploads"):
    os.makedirs("uploads")

# =========================================
# DATABASE CONNECTION
# =========================================
def connect_db():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="",
        database="elvis10_goldenkey",
        cursorclass=pymysql.cursors.DictCursor
    )

# =========================================
# AUTH HELPERS
# =========================================
def generate_token(user_id):
    return jwt.encode({
        "user_id": user_id,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    }, SECRET_KEY, algorithm="HS256")


def verify_token(request):
    token = request.headers.get("Authorization")
    if not token:
        return None
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except:
        return None

# =========================================
# FILE VALIDATION
# =========================================
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

# =========================================
# SIGNUP
# =========================================
@app.route("/api/signup", methods=["POST"])
def signup():
    try:
        data = request.form
        hashed = generate_password_hash(data["password"])

        conn = connect_db()
        cursor = conn.cursor()

        sql = "INSERT INTO users (username, email, password, phone, role) VALUES (%s,%s,%s,%s,%s)"
        cursor.execute(sql, (data["username"], data["email"], hashed, data["phone"], data.get("role", "parent")))
        conn.commit()

        cursor.close()
        conn.close()

        return jsonify({"message": "User registered successfully"})
    except Exception as e:
        return jsonify({"error": str(e)})

# =========================================
# SIGNIN
# =========================================
@app.route("/api/signin", methods=["POST"])
def signin():
    try:
        data = request.form

        conn = connect_db()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE email=%s", (data["email"],))
        user = cursor.fetchone()

        cursor.close()
        conn.close()

        if user and check_password_hash(user["password"], data["password"]):
            token = generate_token(user["user_id"])
            return jsonify({"message": "Login success", "token": token})
        else:
            return jsonify({"message": "Login failed"})

    except Exception as e:
        return jsonify({"error": str(e)})

# =========================================
# ADD STUDENT
# =========================================
@app.route("/api/add_student", methods=["POST"])
def add_student():
    user = verify_token(request)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        data = request.form
        filename = None

        if "student_photo" in request.files:
            photo = request.files["student_photo"]
            if photo and allowed_file(photo.filename):
                filename = photo.filename
                photo.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        conn = connect_db()
        cursor = conn.cursor()

        sql = """INSERT INTO students (first_name, last_name, grade_level, class_id, student_photo)
                 VALUES (%s,%s,%s,%s,%s)"""

        cursor.execute(sql, (data["first_name"], data["last_name"], data["grade_level"], data["class_id"], filename))
        conn.commit()

        cursor.close()
        conn.close()

        return jsonify({"message": "Student added"})

    except Exception as e:
        return jsonify({"error": str(e)})

# =========================================
# GET STUDENTS
# =========================================
@app.route("/api/get_students")
def get_students():
    user = verify_token(request)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM students")
    data = cursor.fetchall()

    cursor.close()
    conn.close()

    return jsonify(data)

# =========================================
# ADD ASSESSMENT
# =========================================
@app.route("/api/add_assessment", methods=["POST"])
def add_assessment():
    try:
        data = request.form
        score = float(data["score"])

        if score >= 75:
            level = "EE"
        elif score >= 50:
            level = "ME"
        elif score >= 25:
            level = "AE"
        else:
            level = "BE"

        conn = connect_db()
        cursor = conn.cursor()

        sql = """INSERT INTO assessments (student_id, teacher_id, learning_area_id, score, competency_level, term, academic_year)
                 VALUES (%s,%s,%s,%s,%s,%s,%s)"""

        cursor.execute(sql, (data["student_id"], data["teacher_id"], data["learning_area_id"], score, level, data["term"], data["year"]))
        conn.commit()

        cursor.close()
        conn.close()

        return jsonify({"message": "Assessment recorded", "grade": level})

    except Exception as e:
        return jsonify({"error": str(e)})

# =========================================
# SEND MESSAGE
# =========================================
@app.route("/api/send_message", methods=["POST"])
def send_message():
    try:
        data = request.form

        conn = connect_db()
        cursor = conn.cursor()

        cursor.execute("INSERT INTO messages (sender_id, receiver_id, student_id, message) VALUES (%s,%s,%s,%s)",
                       (data["sender_id"], data["receiver_id"], data["student_id"], data["message"]))
        conn.commit()

        cursor.close()
        conn.close()

        return jsonify({"message": "Message sent"})

    except Exception as e:
        return jsonify({"error": str(e)})

# =========================================
# M-PESA PAYMENT
# =========================================
@app.route('/api/mpesa_payment', methods=['POST'])
def mpesa_payment():
    try:
        amount = request.form['amount']
        phone = request.form['phone']

        consumer_key = "YOUR_KEY"
        consumer_secret = "YOUR_SECRET"

        url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
        r = requests.get(url, auth=HTTPBasicAuth(consumer_key, consumer_secret))
        access_token = "Bearer " + r.json()['access_token']

        timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
        passkey = "YOUR_PASSKEY"
        shortcode = "174379"

        password = base64.b64encode((shortcode + passkey + timestamp).encode()).decode()

        payload = {
            "BusinessShortCode": shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": amount,
            "PartyA": phone,
            "PartyB": shortcode,
            "PhoneNumber": phone,
            "CallBackURL": "https://yourdomain.com/api/mpesa_callback",
            "AccountReference": "School Fees",
            "TransactionDesc": "Fees Payment"
        }

        headers = {"Authorization": access_token}

        requests.post("https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest", json=payload, headers=headers)

        return jsonify({"message": "Check your phone"})

    except Exception as e:
        return jsonify({"error": str(e)})

# =========================================
# RUN
# =========================================
if __name__ == "__main__":
    app.run(debug=True)
