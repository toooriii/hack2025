import pandas as pd
import numpy as np
from app.database import SessionLocal
from app.models import ClientMLData


def create_test_data():
    db = SessionLocal()

    try:
        num_records = 50
        test_data = {
            'id': range(1, num_records + 1),
            'dt': pd.to_datetime(['2024-01-01'] * num_records),
            'salary_6to12m_avg': np.random.normal(50000, 20000, num_records),
            'age': np.random.randint(20, 65, num_records),
            'turn_cur_cr_avg_v2': np.random.normal(10000, 5000, num_records),
            'incomeValue': np.random.normal(45000, 15000, num_records),
            'gender': np.random.choice(['M', 'F'], num_records),
            'curr_rur_amt_cm_avg': np.random.normal(5000, 2000, num_records),
            'hdb_bki_total_max_limit': np.random.normal(100000, 50000, num_records),
            'dp_ils_avg_salary_1y': np.random.normal(48000, 18000, num_records),
            'adminarea': np.random.choice(['Москва', 'СПб', 'Новосибирск'], num_records)
        }

        for column in ClientMLData.__table__.columns:
            col_name = column.name
            if col_name not in test_data and col_name not in ['id', 'created_at', 'dt']:
                if 'amount' in col_name or 'sum' in col_name or 'avg' in col_name:
                    test_data[col_name] = np.random.normal(1000, 500, num_records)
                elif 'cnt' in col_name or 'flag' in col_name:
                    test_data[col_name] = np.random.randint(0, 10, num_records)
                else:
                    test_data[col_name] = np.zeros(num_records)

        df = pd.DataFrame(test_data)

        db.query(ClientMLData).delete()

        records_loaded = 0
        for _, row in df.iterrows():
            ml_data = ClientMLData()
            for column in ClientMLData.__table__.columns:
                col_name = column.name
                if col_name in row and pd.notna(row[col_name]):
                    setattr(ml_data, col_name, row[col_name])
            db.add(ml_data)
            records_loaded += 1

        db.commit()
        print(f"✅ Создано {records_loaded} тестовых записей в client_ml_data")

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    create_test_data()