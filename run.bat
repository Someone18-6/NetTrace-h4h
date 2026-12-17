@echo off
cd /d %~dp0
if not exist .env (copy .env.example .env & notepad .env)
if not exist .venv py -m venv .venv
call .venv\Scripts\activate
pip install -q -r requirements.txt
streamlit run app.py
pause
