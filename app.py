from flask import Flask, request, g, render_template_string, redirect, url_for, flash
import sqlite3, re, os

DB_PATH = os.path.join(os.path.dirname(__file__), 'data.db')
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'cambiame_por_una_var_env_segura')

def get_db():
    if '_db' not in g:
        g._db = sqlite3.connect(DB_PATH)
        g._db.row_factory = sqlite3.Row
    return g._db

@app.teardown_appcontext
def close_db(error):
    db = g.pop('_db', None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.execute('''CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        message TEXT NOT NULL
    )''')
    db.commit()

with app.app_context():
    init_db()

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def validate_input(name, email, message):
    errors = []
    if not name.strip():
        errors.append("Nombre requerido")
    if not email.strip() or not EMAIL_RE.match(email):
        errors.append("Correo inválido")
    if not message.strip():
        errors.append("Mensaje requerido")
    return errors

HTML = """
<!doctype html>
<html><head><meta charset=utf-8><title>Contacto</title></head><body>
<h1>Formulario seguro</h1>
{% with msgs = get_flashed_messages() %}{% for m in msgs %}<p>{{m}}</p>{% endfor %}{% endwith %}
<form method=post action="{{ url_for('submit') }}">
Nombre: <input name=name required><br>
Correo: <input name=email type=email required><br>
Mensaje:<br><textarea name=message required></textarea><br>
<button type=submit>Enviar</button>
</form>
<h2>Mensajes</h2>
<ul>
{% for r in rows %}<li>{{r['name']|e}} ({{r['email']|e}}): {{r['message']|e}}</li>{% endfor %}
</ul>
</body></html>
"""

@app.route('/')
def index():
    rows = get_db().execute('SELECT * FROM messages ORDER BY id DESC').fetchall()
    return render_template_string(HTML, rows=rows)

@app.route('/submit', methods=['POST'])
def submit():
    name = request.form['name']
    email = request.form['email']
    message = request.form['message']
    errs = validate_input(name,email,message)
    if errs:
        for e in errs: flash(e)
        return redirect(url_for('index'))
    db = get_db()
    db.execute('INSERT INTO messages (name,email,message) VALUES (?,?,?)',
               (name.strip(), email.strip(), message.strip()))
    db.commit()
    flash("Mensaje guardado")
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)), debug=True)
