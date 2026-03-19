from flask import Flask, jsonify, request
from flask_cors import CORS
import mysql.connector
import redis
import os

app = Flask(__name__)
CORS(app)

# Redis cache connection
cache = redis.Redis(host=os.getenv('REDIS_HOST', 'cache'), port=6379)

# Database connection
def get_db():
    return mysql.connector.connect(
        host=os.getenv('DB_HOST', 'database'),
        user=os.getenv('DB_USER', 'root'),
        password=os.getenv('DB_PASSWORD', 'secret'),
        database=os.getenv('DB_NAME', 'companydb')
    )

@app.route('/api/users', methods=['GET'])
def get_users():
    # Try cache first
    cached = cache.get('users')
    if cached:
        return jsonify({'source': 'cache', 'users': eval(cached)})
    
    # Get from database
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT id, name FROM users")
    users = [{'id': row[0], 'name': row[1]} for row in cursor.fetchall()]
    
    # Save to cache
    cache.set('users', str(users), ex=30)
    
    return jsonify({'source': 'database', 'users': users})

@app.route('/api/users', methods=['POST'])
def add_user():
    data = request.get_json()
    name = data.get('name')
    
    db = get_db()
    cursor = db.cursor()
    cursor.execute("INSERT INTO users (name) VALUES (%s)", (name,))
    db.commit()
    
    # Clear cache so next GET is fresh
    cache.delete('users')
    
    return jsonify({'message': f'User {name} added!'})

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'backend is running!'})

@app.route('/api/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
    db.commit()
    cache.delete('users')
    return jsonify({'message': f'User deleted!'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)