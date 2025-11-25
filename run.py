from app import create_app
from dotenv import load_dotenv
import os

load_dotenv()  
app = create_app()

if __name__ == "__main__":
    from app.extensions import db
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5000, debug=True)
