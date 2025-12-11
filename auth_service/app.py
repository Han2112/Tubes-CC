from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2
import jwt
import datetime
import bcrypt
import os
import time

app = Flask(__name__)
CORS(app)

app.config['SECRET_KEY'] = os.getenv('JWT_SECRET', 'rahasia_super_aman')
DB_URL = os.getenv('DATABASE_URL')

def get_db_connection():
    retries = 5
    while retries > 0:
        try:
            conn = psycopg2.connect(DB_URL)
            return conn
        except:
            time.sleep(2)
            retries -= 1
    return None

def init_db():
    conn = get_db_connection()
    if conn:
        cur = conn.cursor()
        cur.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL, 
                role VARCHAR(20) NOT NULL
            );
        ''')
        
        # Seeding Admin
        cur.execute("SELECT * FROM users WHERE username = 'admin'")
        if cur.fetchone() is None:
            pw_hash = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            cur.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, %s)", 
                        ('admin', pw_hash, 'admin'))
        
        conn.commit()
        cur.close()
        conn.close()

with app.app_context():
    init_db()

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    role = data.get('role', 'user') 

    if not username or not password:
        return jsonify({"message": "Username and password required"}), 400

    hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute('INSERT INTO users (username, password, role) VALUES (%s, %s, %s)', 
                    (username, hashed_pw, role))
        conn.commit()
        return jsonify({"message": "User created successfully"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close()
        conn.close()

# --- FITUR BARU: UPDATE USERNAME ---
@app.route('/update-account', methods=['PUT'])
def update_account():
    data = request.get_json()
    old_username = data.get('old_username')
    new_username = data.get('new_username')

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        # Update username di tabel users
        cur.execute('UPDATE users SET username = %s WHERE username = %s', 
                    (new_username, old_username))
        conn.commit()
        if cur.rowcount == 0:
             return jsonify({"message": "User not found"}), 404
        return jsonify({"message": "Account updated successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close()
        conn.close()

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, username, password, role FROM users WHERE username = %s', (username,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if user:
        stored_hash = user[2]
        if bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
            token = jwt.encode({
                'user_id': user[0],
                'role': user[3],
                'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
            }, app.config['SECRET_KEY'], algorithm="HS256")
            return jsonify({"token": token, "role": user[3]})
    
    return jsonify({"message": "Invalid credentials"}), 401

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)