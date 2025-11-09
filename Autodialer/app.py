from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
import numpy as np
import re

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///autodialer.db'
db = SQLAlchemy(app)


# ----------------- MODEL -----------------
class CallLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    phone_number = db.Column(db.String(15), nullable=False)
    status = db.Column(db.String(10), nullable=False)


# Initialize DB once
with app.app_context():
    db.create_all()


# ----------------- CONTROLLERS -----------------

@app.route('/')
def index():
    """Home page"""
    return render_template('index.html')


@app.route('/simulate', methods=['POST'])
def simulate():
    """Handles bulk input (textarea with many numbers)"""
    numbers_input = request.form['numbers']
    # Split by newline and strip spaces
    numbers = [n.strip() for n in numbers_input.split('\n') if n.strip()]

    lam = 0.7  # mean rate of success
    for num in numbers:
        # Validate: only accept 10-digit phone numbers
        if not re.fullmatch(r'\d{10}', num):
            continue

        call_result = np.random.poisson(lam=lam)
        status = "Success" if call_result >= 1 else "Failed"
        new_call = CallLog(phone_number=num, status=status)
        db.session.add(new_call)

    db.session.commit()
    return redirect(url_for('results'))


@app.route('/ai', methods=['POST'])
def ai():
    """AI-style input — e.g., 'Make a call to 9876543210' """
    prompt = request.form['ai_prompt'].strip()

    # Extract only valid 10-digit numbers (ignore any "times" or counts)
    numbers = re.findall(r'\b\d{10}\b', prompt)
    if not numbers:
        return "No valid 10-digit phone number found in your prompt."

    lam = 0.45
    for num in numbers:
        call_result = np.random.poisson(lam=lam)
        status = "Success" if call_result >= 1 else "Failed"
        new_call = CallLog(phone_number=num, status=status)
        db.session.add(new_call)

    db.session.commit()
    return redirect(url_for('results'))


@app.route('/results')
def results():
    """Display all call logs"""
    logs = CallLog.query.order_by(CallLog.id.desc()).all()
    return render_template('results.html', logs=logs)


if __name__ == '__main__':
    app.run(debug=True)
