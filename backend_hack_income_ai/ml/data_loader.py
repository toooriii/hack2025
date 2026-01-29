import pandas as pd
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from app.database import SessionLocal
from app.models import ClientMLData


def load_ml_data_to_db(csv_path='hackathon_income_train.csv'):
    """Загружает данные из CSV в таблицу client_ml_data"""
    db = SessionLocal()

    try:
        df = pd.read_csv(csv_path, decimal=',', sep=';')
        print(f"📊 Загружено {len(df)} строк из CSV")

        db.query(ClientMLData).delete()

        for _, row in df.iterrows():
            ml_data = ClientMLData()

            for column in ClientMLData.__table__.columns:
                col_name = column.name
                if col_name in row and pd.notna(row[col_name]):
                    setattr(ml_data, col_name, row[col_name])

            db.add(ml_data)

        db.commit()
        print(f"✅ Успешно загружено {len(df)} записей в client_ml_data")

    except Exception as e:
        print(f"❌ Ошибка загрузки: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    load_ml_data_to_db()