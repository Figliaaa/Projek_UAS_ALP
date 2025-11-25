# Photocopy Shop (minimal auth + models)

## Setup (lokal)
1. Buat virtualenv:
   python -m venv venv
   source venv/bin/activate    # Linux/Mac
   venv\Scripts\activate       # Windows

2. Install deps:
   pip install -r requirements.txt

3. Buat file .env berdasarkan .env.example dan isi DATABASE_URL (contoh freesqldatabase):
   DATABASE_URL=mysql+pymysql://username:password@host:3306/dbname

4. Run app:
   python run.py

5. Buka http://localhost:5000
   - Register: http://localhost:5000/auth/register
   - Login: http://localhost:5000/auth/login
