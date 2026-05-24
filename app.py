"""
DRIP Outfit App — Flask Backend
Run: pip install flask flask-cors flask-jwt-extended && python app.py
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager, create_access_token,
    jwt_required, get_jwt_identity
)
import sqlite3
import hashlib
import os
from datetime import timedelta

app = Flask(__name__)
app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET', 'drip-secret-key-change-in-prod')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=7)

CORS(app)
jwt = JWTManager(app)

DB_PATH = 'drip.db'


# ─── DB HELPERS ───────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT    NOT NULL,
            email     TEXT    UNIQUE NOT NULL,
            password  TEXT    NOT NULL,
            created   TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS wardrobe_items (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            name       TEXT    NOT NULL,
            category   TEXT    NOT NULL,
            color      TEXT,
            season     TEXT,
            brand      TEXT,
            price      REAL    DEFAULT 0,
            emoji      TEXT    DEFAULT '👕',
            worn_count INTEGER DEFAULT 0,
            created    TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS outfits (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            name        TEXT    NOT NULL,
            category    TEXT,
            season      TEXT,
            occasion    TEXT,
            rating      REAL    DEFAULT 0,
            notes       TEXT,
            created     TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS outfit_items (
            outfit_id INTEGER NOT NULL,
            item_id   INTEGER NOT NULL,
            PRIMARY KEY (outfit_id, item_id),
            FOREIGN KEY (outfit_id) REFERENCES outfits(id),
            FOREIGN KEY (item_id)   REFERENCES wardrobe_items(id)
        );

        CREATE TABLE IF NOT EXISTS wear_logs (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            item_id    INTEGER,
            outfit_id  INTEGER,
            worn_date  TEXT    DEFAULT (date('now')),
            notes      TEXT,
            FOREIGN KEY (user_id)   REFERENCES users(id),
            FOREIGN KEY (item_id)   REFERENCES wardrobe_items(id),
            FOREIGN KEY (outfit_id) REFERENCES outfits(id)
        );
    """)

    conn.commit()
    conn.close()
    print("✅ Database initialized.")


# ─── AUTH ROUTES ──────────────────────────────────────────────

@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not name or not email or not password:
        return jsonify({'error': 'All fields are required'}), 400
    if len(password) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400

    conn = get_db()
    try:
        conn.execute(
            'INSERT INTO users (name, email, password) VALUES (?, ?, ?)',
            (name, email, hash_password(password))
        )
        conn.commit()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        token = create_access_token(identity=user['id'])
        return jsonify({
            'token': token,
            'user': {'id': user['id'], 'name': user['name'], 'email': user['email']}
        }), 201
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Email already registered'}), 409
    finally:
        conn.close()


@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    conn = get_db()
    user = conn.execute(
        'SELECT * FROM users WHERE email = ? AND password = ?',
        (email, hash_password(password))
    ).fetchone()
    conn.close()

    if not user:
        return jsonify({'error': 'Invalid email or password'}), 401

    token = create_access_token(identity=user['id'])
    return jsonify({
        'token': token,
        'user': {'id': user['id'], 'name': user['name'], 'email': user['email']}
    })


@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def me():
    user_id = get_jwt_identity()
    conn = get_db()
    user = conn.execute('SELECT id, name, email, created FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify(dict(user))


# ─── WARDROBE ROUTES ──────────────────────────────────────────

@app.route('/api/wardrobe', methods=['GET'])
@jwt_required()
def get_wardrobe():
    user_id = get_jwt_identity()
    category = request.args.get('category')
    season = request.args.get('season')

    query = 'SELECT * FROM wardrobe_items WHERE user_id = ?'
    params = [user_id]

    if category:
        query += ' AND category = ?'
        params.append(category)
    if season:
        query += ' AND season = ?'
        params.append(season)

    query += ' ORDER BY created DESC'

    conn = get_db()
    items = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(i) for i in items])


@app.route('/api/wardrobe', methods=['POST'])
@jwt_required()
def add_item():
    user_id = get_jwt_identity()
    data = request.get_json()

    required = ['name', 'category']
    for field in required:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400

    conn = get_db()
    cur = conn.execute(
        '''INSERT INTO wardrobe_items
           (user_id, name, category, color, season, brand, price, emoji)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
        (
            user_id,
            data['name'],
            data['category'],
            data.get('color', ''),
            data.get('season', 'All Year'),
            data.get('brand', ''),
            data.get('price', 0),
            data.get('emoji', '👕'),
        )
    )
    conn.commit()
    item_id = cur.lastrowid
    item = conn.execute('SELECT * FROM wardrobe_items WHERE id = ?', (item_id,)).fetchone()
    conn.close()
    return jsonify(dict(item)), 201


@app.route('/api/wardrobe/<int:item_id>', methods=['PUT'])
@jwt_required()
def update_item(item_id):
    user_id = get_jwt_identity()
    data = request.get_json()

    conn = get_db()
    item = conn.execute(
        'SELECT * FROM wardrobe_items WHERE id = ? AND user_id = ?',
        (item_id, user_id)
    ).fetchone()

    if not item:
        conn.close()
        return jsonify({'error': 'Item not found'}), 404

    fields = ['name', 'category', 'color', 'season', 'brand', 'price', 'emoji']
    updates = {f: data[f] for f in fields if f in data}
    if updates:
        set_clause = ', '.join(f'{k} = ?' for k in updates)
        conn.execute(
            f'UPDATE wardrobe_items SET {set_clause} WHERE id = ?',
            list(updates.values()) + [item_id]
        )
        conn.commit()

    item = conn.execute('SELECT * FROM wardrobe_items WHERE id = ?', (item_id,)).fetchone()
    conn.close()
    return jsonify(dict(item))


@app.route('/api/wardrobe/<int:item_id>', methods=['DELETE'])
@jwt_required()
def delete_item(item_id):
    user_id = get_jwt_identity()
    conn = get_db()
    result = conn.execute(
        'DELETE FROM wardrobe_items WHERE id = ? AND user_id = ?',
        (item_id, user_id)
    )
    conn.commit()
    conn.close()
    if result.rowcount == 0:
        return jsonify({'error': 'Item not found'}), 404
    return jsonify({'message': 'Item deleted'})


@app.route('/api/wardrobe/<int:item_id>/wear', methods=['POST'])
@jwt_required()
def log_wear(item_id):
    user_id = get_jwt_identity()
    conn = get_db()
    conn.execute(
        'UPDATE wardrobe_items SET worn_count = worn_count + 1 WHERE id = ? AND user_id = ?',
        (item_id, user_id)
    )
    conn.execute(
        'INSERT INTO wear_logs (user_id, item_id) VALUES (?, ?)',
        (user_id, item_id)
    )
    conn.commit()
    item = conn.execute('SELECT * FROM wardrobe_items WHERE id = ?', (item_id,)).fetchone()
    conn.close()
    return jsonify(dict(item))


# ─── OUTFIT ROUTES ────────────────────────────────────────────

@app.route('/api/outfits', methods=['GET'])
@jwt_required()
def get_outfits():
    user_id = get_jwt_identity()
    conn = get_db()
    outfits = conn.execute(
        'SELECT * FROM outfits WHERE user_id = ? ORDER BY created DESC',
        (user_id,)
    ).fetchall()

    result = []
    for outfit in outfits:
        o = dict(outfit)
        items = conn.execute(
            '''SELECT w.* FROM wardrobe_items w
               JOIN outfit_items oi ON oi.item_id = w.id
               WHERE oi.outfit_id = ?''',
            (o['id'],)
        ).fetchall()
        o['items'] = [dict(i) for i in items]
        result.append(o)

    conn.close()
    return jsonify(result)


@app.route('/api/outfits', methods=['POST'])
@jwt_required()
def create_outfit():
    user_id = get_jwt_identity()
    data = request.get_json()

    if not data.get('name'):
        return jsonify({'error': 'Outfit name is required'}), 400

    conn = get_db()
    cur = conn.execute(
        '''INSERT INTO outfits (user_id, name, category, season, occasion, notes)
           VALUES (?, ?, ?, ?, ?, ?)''',
        (
            user_id,
            data['name'],
            data.get('category', 'Casual'),
            data.get('season', 'All Year'),
            data.get('occasion', ''),
            data.get('notes', ''),
        )
    )
    outfit_id = cur.lastrowid

    for item_id in data.get('item_ids', []):
        conn.execute(
            'INSERT OR IGNORE INTO outfit_items (outfit_id, item_id) VALUES (?, ?)',
            (outfit_id, item_id)
        )

    conn.commit()
    outfit = conn.execute('SELECT * FROM outfits WHERE id = ?', (outfit_id,)).fetchone()
    conn.close()
    return jsonify(dict(outfit)), 201


@app.route('/api/outfits/<int:outfit_id>', methods=['DELETE'])
@jwt_required()
def delete_outfit(outfit_id):
    user_id = get_jwt_identity()
    conn = get_db()
    conn.execute('DELETE FROM outfit_items WHERE outfit_id = ?', (outfit_id,))
    result = conn.execute(
        'DELETE FROM outfits WHERE id = ? AND user_id = ?',
        (outfit_id, user_id)
    )
    conn.commit()
    conn.close()
    if result.rowcount == 0:
        return jsonify({'error': 'Outfit not found'}), 404
    return jsonify({'message': 'Outfit deleted'})


# ─── ANALYTICS ROUTES ─────────────────────────────────────────

@app.route('/api/analytics', methods=['GET'])
@jwt_required()
def get_analytics():
    user_id = get_jwt_identity()
    conn = get_db()

    total_items = conn.execute(
        'SELECT COUNT(*) as c FROM wardrobe_items WHERE user_id = ?', (user_id,)
    ).fetchone()['c']

    total_outfits = conn.execute(
        'SELECT COUNT(*) as c FROM outfits WHERE user_id = ?', (user_id,)
    ).fetchone()['c']

    total_wears = conn.execute(
        'SELECT SUM(worn_count) as s FROM wardrobe_items WHERE user_id = ?', (user_id,)
    ).fetchone()['s'] or 0

    by_category = conn.execute(
        '''SELECT category, COUNT(*) as count, SUM(worn_count) as wears
           FROM wardrobe_items WHERE user_id = ?
           GROUP BY category ORDER BY wears DESC''',
        (user_id,)
    ).fetchall()

    top_items = conn.execute(
        '''SELECT name, category, worn_count, emoji
           FROM wardrobe_items WHERE user_id = ?
           ORDER BY worn_count DESC LIMIT 5''',
        (user_id,)
    ).fetchall()

    conn.close()

    return jsonify({
        'total_items': total_items,
        'total_outfits': total_outfits,
        'total_wears': total_wears,
        'by_category': [dict(r) for r in by_category],
        'top_items': [dict(r) for r in top_items],
    })


# ─── HEALTH CHECK ─────────────────────────────────────────────

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'app': 'DRIP Fashion API', 'version': '1.0.0'})


# ─── MAIN ─────────────────────────────────────────────────────

if __name__ == '__main__':
    init_db()
    print("🚀 DRIP API running at http://localhost:5000")
    app.run(debug=True, port=5000)
