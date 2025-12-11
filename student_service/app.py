from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2
import os
import time
import requests
import jwt

app = Flask(__name__)
CORS(app)

DB_URL = os.getenv('DATABASE_URL')
AUTH_SERVICE_URL = os.getenv('AUTH_SERVICE_URL', 'http://auth_service:5000')
JWT_SECRET = os.getenv('JWT_SECRET', 'rahasia_super_aman')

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
            CREATE TABLE IF NOT EXISTS students (
                id SERIAL PRIMARY KEY,
                nisn VARCHAR(20) UNIQUE NOT NULL,
                nama VARCHAR(100) NOT NULL,
                kelas VARCHAR(20) NOT NULL,
                jurusan VARCHAR(50) NOT NULL,
                username_akun VARCHAR(50) 
            );
        ''')
        conn.commit()
        cur.close()
        conn.close()

with app.app_context():
    init_db()

# --- VALIDASI TOKEN --
def validate_token():
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        return None, "Token missing"
    
    try:
        token = auth_header.split(" ")[1]
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return payload, None
    except jwt.ExpiredSignatureError:
        return None, "Token expired"
    except jwt.InvalidTokenError:
        return None, "Invalid token"
    except Exception:
        return None, "Token error"

# --- READ ---
@app.route('/students', methods=['GET'])
def get_students():
    # 1. Validasi Token Dulu!
    user_info, error = validate_token()
    if error:
        return jsonify({"error": error}), 401
    
    requesting_role = user_info.get('role')
    requesting_user = request.headers.get('X-User')

    conn = get_db_connection()
    cur = conn.cursor()

    if requesting_role == 'admin':
        cur.execute('SELECT * FROM students ORDER BY id ASC')
    else:
        cur.execute('SELECT * FROM students WHERE username_akun = %s', (requesting_user,))

    students = cur.fetchall()
    cur.close()
    conn.close()
    
    result = []
    for s in students:
        result.append({
            "id": s[0],
            "nisn": s[1],
            "nama": s[2],
            "kelas": s[3],
            "jurusan": s[4],
            "username_akun": s[5] if len(s) > 5 else ""
        })
    return jsonify(result)

# --- CREATE ---
@app.route('/students', methods=['POST'])
def add_student():
    user_info, error = validate_token()
    if error: return jsonify({"error": error}), 401

    if user_info.get('role') != 'admin':
        return jsonify({"error": "Akses Ditolak. Hanya Admin."}), 403

    data = request.get_json()
    nisn = data.get('nisn')
    nama = data.get('nama')
    kelas = data.get('kelas')
    jurusan = data.get('jurusan')
    username_akun = data.get('username_akun')
    
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute('INSERT INTO students (nisn, nama, kelas, jurusan, username_akun) VALUES (%s, %s, %s, %s, %s)',
                    (nisn, nama, kelas, jurusan, username_akun))
        conn.commit()
        return jsonify({"message": "Data siswa berhasil dibuat"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close()
        conn.close()

# --- UPDATE ---
@app.route('/students/<int:id>', methods=['PUT'])
def update_student(id):
    user_info, error = validate_token()
    if error: return jsonify({"error": error}), 401
    
    requesting_role = user_info.get('role')
    requesting_user = request.headers.get('X-User')

    data = request.get_json()
    nisn = data.get('nisn')
    nama = data.get('nama')
    kelas = data.get('kelas')
    jurusan = data.get('jurusan')
    new_username_akun = data.get('username_akun')

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute('SELECT username_akun FROM students WHERE id = %s', (id,))
        row = cur.fetchone()
        if not row:
            return jsonify({"error": "Data siswa tidak ditemukan"}), 404
        
        old_username_akun = row[0]

        if requesting_role != 'admin' and old_username_akun != requesting_user:
             return jsonify({"error": "Anda tidak berhak mengedit data ini"}), 403

        cur.execute('''
            UPDATE students 
            SET nisn = %s, nama = %s, kelas = %s, jurusan = %s, username_akun = %s
            WHERE id = %s
        ''', (nisn, nama, kelas, jurusan, new_username_akun, id))
        conn.commit()

        if old_username_akun and new_username_akun and (old_username_akun != new_username_akun):
            try:
                requests.put(f"{AUTH_SERVICE_URL}/update-account", json={
                    "old_username": old_username_akun,
                    "new_username": new_username_akun
                })
            except Exception as e:
                print(f"Gagal sync ke Auth Service: {e}")

        return jsonify({"message": "Data berhasil diupdate"})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close()
        conn.close()

# --- DELETE ---
@app.route('/students/<int:id>', methods=['DELETE'])
def delete_student(id):
    user_info, error = validate_token()
    if error: return jsonify({"error": error}), 401

    if user_info.get('role') != 'admin':
        return jsonify({"error": "Akses Ditolak. Hanya Admin."}), 403

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute('DELETE FROM students WHERE id = %s', (id,))
        conn.commit()
        return jsonify({"message": "Data berhasil dihapus"})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cur.close()
        conn.close()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)