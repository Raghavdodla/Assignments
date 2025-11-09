from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
import numpy as np
import re
import os
import requests
from dotenv import load_dotenv

load_dotenv()

PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
if not PERPLEXITY_API_KEY:
    raise ValueError("Please set your PERPLEXITY_API_KEY in the .env file")

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///blogpost.db'
db = SQLAlchemy(app)

# ------------------- Database Models -------------------
class CallLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    phone_number = db.Column(db.String(15), nullable=False)
    status = db.Column(db.String(10), nullable=False)

class BlogPost(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)

with app.app_context():
    db.create_all()

# ------------------- Routes -------------------
@app.route('/')
def index():
    return render_template('index.html')

# Simulate call for textarea input
@app.route('/simulate', methods=['POST'])
def simulate():
    numbers_input = request.form['numbers']
    numbers = [n.strip() for n in numbers_input.split('\n') if n.strip()]

    lam = 0.45  # average call success rate
    for num in numbers:
        call_result = np.random.poisson(lam=lam)
        status = "Success" if call_result >= 1 else "Failed"
        db.session.add(CallLog(phone_number=num, status=status))
    db.session.commit()

    return redirect(url_for('results'))

# AI prompt for call
@app.route('/ai', methods=['POST'])
def ai():
    prompt = request.form['ai_prompt']
    numbers = re.findall(r'\b\d{10}\b', prompt)
    if not numbers:
        return "No valid 10-digit numbers found in your prompt."

    lam = 0.5
    for num in numbers:
        call_result = np.random.poisson(lam=lam)
        status = "Success" if call_result >= 1 else "Failed"
        db.session.add(CallLog(phone_number=num, status=status))
    db.session.commit()

    return redirect(url_for('results'))

# Show call logs
@app.route('/results')
def results():
    logs = CallLog.query.all()
    return render_template('results.html', logs=logs)

# ------------------- Blog Generation -------------------
@app.route('/blog', methods=['GET', 'POST'])
def blog():
    if request.method == 'POST':
        titles_text = request.form['titles']
        titles = [t.strip() for t in titles_text.split('\n') if t.strip()]

        for title in titles:
            try:
                headers = {"Authorization": f"Bearer {PERPLEXITY_API_KEY}"}
                payload = {
                    "model": "sonar-pro",
                    "messages": [
                        {"role": "system", "content": "You are a helpful programming article writer."},
                        {"role": "user", "content": f"Write a programming article titled '{title}' in about 150-200 words."}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 400
                }
                resp = requests.post("https://api.perplexity.ai/chat/completions", json=payload, headers=headers)
                resp.raise_for_status()
                data = resp.json()
                body = data["choices"][0]["message"]["content"]

                db.session.add(BlogPost(title=title, body=body))
            except Exception as e:
                print(f"Error generating content for '{title}': {e}")
        db.session.commit()
        return redirect(url_for('show_blog'))

    return render_template('blog.html')

@app.route('/show_blog')
def show_blog():
    posts = BlogPost.query.all()
    return render_template('show_blog.html', posts=posts)

# ------------------- Run -------------------
if __name__ == '__main__':
    app.run(debug=True)
