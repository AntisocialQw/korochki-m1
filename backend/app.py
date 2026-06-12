from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import pymysql
from werkzeug.security import generate_password_hash, check_password_hash
import re
from datetime import datetime, date
import os

app = Flask(__name__, static_folder='../frontend', static_url_path='')
CORS(app)

# --- Конфигурация БД ---
DB_CONFIG = {
    "host": "127.0.0.1",
    "user": "root",
    "password": "",
    "database": "korochki",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor
}

# --- Функция подключения к БД ---
def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ (Валидация) ---
def validate_login(login):
    return re.match(r'^[A-Za-z0-9]{6,}$', login) is not None

def validate_password(password):
    return len(password) >= 8

def validate_full_name(name):
    return re.match(r'^[А-Яа-яЁё\s\-]+$', name) is not None

def validate_phone(phone):
    return re.match(r'^8\(\d{3}\)\d{3}-\d{2}-\d{2}$', phone) is not None

def validate_email(email):
    return re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email) is not None

# --- ДОРАБОТКА ПО ВАРИАНТУ 17: Проверка возраста родителя и ребенка ---
def calculate_age(birth_date):
    today = date.today()
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))

def validate_child_birth_date(birth_date_str):
    """Ребенку должно быть от 3 до 17 лет"""
    birth_date = datetime.strptime(birth_date_str, '%Y-%m-%d').date()
    age = calculate_age(birth_date)
    return 3 <= age <= 17, age

def validate_parent_birth_date(birth_date_str):
    """Родитель должен быть старше 18 лет"""
    birth_date = datetime.strptime(birth_date_str, '%Y-%m-%d').date()
    age = calculate_age(birth_date)
    return age >= 18, age

# --- МАРШРУТЫ ДЛЯ СТРАНИЦ (Frontend) - ИСПРАВЛЕНО ---
@app.route('/')
def root():
    return send_from_directory(app.static_folder, 'login.html')

@app.route('/login')
def login_page():
    return send_from_directory(app.static_folder, 'login.html')

@app.route('/register')
def register_page():
    return send_from_directory(app.static_folder, 'register.html')

@app.route('/applications')
def applications_page():
    return send_from_directory(app.static_folder, 'applications.html')

@app.route('/create_application')
def create_application_page():
    return send_from_directory(app.static_folder, 'create_application.html')

@app.route('/admin')
def admin_page():
    return send_from_directory(app.static_folder, 'admin.html')

# --- API: РЕГИСТРАЦИЯ (с учетом возраста родителя)---
@app.post('/api/register')
def register():
    data = request.get_json()
    login = data.get('login')
    password = data.get('password')
    full_name = data.get('full_name')
    phone = data.get('phone')
    email = data.get('email')
    birth_date = data.get('birth_date')

    # Валидация
    if not all([login, password, full_name, phone, email, birth_date]):
        return jsonify({"error": "Все поля обязательны"}), 400
    if not validate_login(login):
        return jsonify({"error": "Логин должен содержать минимум 6 символов (латиница+цифры)"}), 400
    if not validate_password(password):
        return jsonify({"error": "Пароль должен быть не менее 8 символов"}), 400
    if not validate_full_name(full_name):
        return jsonify({"error": "ФИО должно содержать только кириллицу, пробелы и дефисы"}), 400
    if not validate_phone(phone):
        return jsonify({"error": "Телефон должен быть в формате 8(XXX)XXX-XX-XX"}), 400
    if not validate_email(email):
        return jsonify({"error": "Некорректный email"}), 400
    
    # Доработка: проверка возраста родителя
    is_parent_age_valid, parent_age = validate_parent_birth_date(birth_date)
    if not is_parent_age_valid:
        return jsonify({"error": f"Родитель должен быть старше 18 лет. Ваш возраст: {parent_age}"}), 400

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Проверка уникальности
            cursor.execute("SELECT id FROM users WHERE login = %s OR email = %s", (login, email))
            if cursor.fetchone():
                return jsonify({"error": "Логин или email уже существует"}), 400
            
            # Хеширование пароля
            hashed_pw = generate_password_hash(password)
            sql = """INSERT INTO users (login, password_hash, full_name, phone, email, birth_date, role_id) 
                     VALUES (%s, %s, %s, %s, %s, %s, 2)"""
            cursor.execute(sql, (login, hashed_pw, full_name, phone, email, birth_date))
            conn.commit()
            return jsonify({"success": True, "user_id": cursor.lastrowid}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()

# --- API: АВТОРИЗАЦИЯ ---
@app.post('/api/login')
def login():
    data = request.get_json()
    login = data.get('login')
    password = data.get('password')
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, password_hash, role_id FROM users WHERE login = %s", (login,))
            user = cursor.fetchone()
            if user and check_password_hash(user['password_hash'], password):
                return jsonify({"success": True, "user_id": user['id'], "role_id": user['role_id']}), 200
            return jsonify({"error": "Неверный логин или пароль"}), 401
    finally:
        conn.close()

# --- API: ПОЛУЧЕНИЕ ДЕТЕЙ ПОЛЬЗОВАТЕЛЯ ---
@app.get('/api/users/<int:user_id>/children')
def get_user_children(user_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, full_name, birth_date, TIMESTAMPDIFF(YEAR, birth_date, CURDATE()) as age FROM children WHERE parent_id = %s", (user_id,))
            children = cursor.fetchall()
            return jsonify(children), 200
    finally:
        conn.close()

# --- API: ДОБАВЛЕНИЕ РЕБЕНКА ---
@app.post('/api/children')
def add_child():
    data = request.get_json()
    parent_id = data.get('parent_id')
    full_name = data.get('full_name')
    birth_date = data.get('birth_date')
    
    if not all([parent_id, full_name, birth_date]):
        return jsonify({"error": "Все поля обязательны"}), 400
    
    is_age_valid, age = validate_child_birth_date(birth_date)
    if not is_age_valid:
        return jsonify({"error": f"Ребенок должен быть от 3 до 17 лет. Возраст: {age}"}), 400
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("INSERT INTO children (parent_id, full_name, birth_date) VALUES (%s, %s, %s)",
                           (parent_id, full_name, birth_date))
            conn.commit()
            return jsonify({"success": True, "child_id": cursor.lastrowid}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()

# --- API: СОЗДАНИЕ ЗАЯВКИ ---
@app.post('/api/applications')
def create_application():
    data = request.get_json()
    user_id = data.get('user_id')
    child_id = data.get('child_id')
    course_name = data.get('course_name')
    start_date = data.get('start_date')
    payment_method_id = data.get('payment_method_id')
    
    if not all([user_id, child_id, course_name, start_date, payment_method_id]):
        return jsonify({"error": "Все поля обязательны"}), 400
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM children WHERE id = %s AND parent_id = %s", (child_id, user_id))
            if not cursor.fetchone():
                return jsonify({"error": "Ребенок не найден или не принадлежит вам"}), 403
                
            sql = """INSERT INTO applications (user_id, child_id, course_name, start_date, payment_method_id, status_id) 
                     VALUES (%s, %s, %s, %s, %s, 1)"""
            cursor.execute(sql, (user_id, child_id, course_name, start_date, payment_method_id))
            conn.commit()
            return jsonify({"success": True, "id": cursor.lastrowid}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()

# --- API: ПОЛУЧЕНИЕ ЗАЯВОК ПОЛЬЗОВАТЕЛЯ ---
@app.get('/api/applications/my')
def get_my_applications():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({"error": "user_id required"}), 400
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            sql = """
                SELECT a.id, a.course_name, a.start_date, a.created_at,
                       c.full_name as child_name, c.birth_date as child_birth,
                       pm.name as payment_method, s.name as status
                FROM applications a
                JOIN children c ON c.id = a.child_id
                JOIN payment_methods pm ON pm.id = a.payment_method_id
                JOIN application_statuses s ON s.id = a.status_id
                WHERE a.user_id = %s
                ORDER BY a.created_at DESC
            """
            cursor.execute(sql, (user_id,))
            applications = cursor.fetchall()
            return jsonify(applications), 200
    finally:
        conn.close()

# --- API: АДМИН - ВСЕ ЗАЯВКИ ---
@app.get('/api/admin/applications')
def admin_get_all_applications():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            sql = """
                SELECT a.id, u.login as user_login, c.full_name as child_name, 
                       a.course_name, a.start_date, s.name as status
                FROM applications a
                JOIN users u ON u.id = a.user_id
                JOIN children c ON c.id = a.child_id
                JOIN application_statuses s ON s.id = a.status_id
                ORDER BY a.created_at DESC
            """
            cursor.execute(sql)
            apps = cursor.fetchall()
            return jsonify(apps), 200
    finally:
        conn.close()

# --- API: АДМИН - ИЗМЕНЕНИЕ СТАТУСА ---
@app.patch('/api/admin/applications/<int:app_id>/status')
def admin_update_status(app_id):
    data = request.get_json()
    status_id = data.get('status_id')
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE applications SET status_id = %s WHERE id = %s", (status_id, app_id))
            conn.commit()
            return jsonify({"success": True}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()

# --- СТАТИЧЕСКИЕ ФАЙЛЫ (CSS и др.) ---
@app.route('/styles.css')
def serve_css():
    return send_from_directory(app.static_folder, 'styles.css')

if __name__ == '__main__':
    app.run(debug=True, port=5000)