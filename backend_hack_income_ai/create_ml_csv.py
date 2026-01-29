import pandas as pd
import numpy as np


def create_test_csv_files():
    n_train = 1000
    n_test = 200

    base_features = [
        'salary_6to12m_avg', 'age', 'turn_cur_cr_avg_v2', 'incomeValue',
        'curr_rur_amt_cm_avg', 'hdb_bki_total_max_limit', 'dp_ils_avg_salary_1y',
        'gender', 'adminarea', 'dp_ils_avg_salary_2y', 'dp_ils_avg_salary_3y'
    ]

    train_data = {}
    for feature in base_features:
        if feature in ['gender', 'adminarea']:
            train_data[feature] = np.random.choice(
                ['M', 'F'] if feature == 'gender' else ['Москва', 'СПб', 'Новосибирск'], n_train)
        elif feature == 'age':
            train_data[feature] = np.random.randint(20, 65, n_train)
        else:
            train_data[feature] = np.random.normal(50000, 20000, n_train)

    train_data['dt'] = pd.date_range(start='2024-01-01', periods=n_train, freq='D')
    train_data['target'] = train_data['salary_6to12m_avg'] * 0.8 + np.random.normal(0, 5000, n_train)
    train_data['w'] = np.random.uniform(0.5, 1.5, n_train)
    train_data['id'] = range(1, n_train + 1)

    train_df = pd.DataFrame(train_data)
    train_df.to_csv('hackathon_income_train.csv', sep=';', decimal=',', index=False)
    print(f"✅ Создан hackathon_income_train.csv с {n_train} записями")

    test_data = {}
    for feature in base_features:
        if feature in ['gender', 'adminarea']:
            test_data[feature] = np.random.choice(
                ['M', 'F'] if feature == 'gender' else ['Москва', 'СПб', 'Новосибирск'], n_test)
        elif feature == 'age':
            test_data[feature] = np.random.randint(20, 65, n_test)
        else:
            test_data[feature] = np.random.normal(50000, 20000, n_test)

    test_data['dt'] = pd.date_range(start='2024-01-01', periods=n_test, freq='D')
    test_data['id'] = range(1, n_test + 1)
    test_df = pd.DataFrame(test_data)
    test_df.to_csv('hackathon_income_test.csv', sep=';', decimal=',', index=False)
    print(f"✅ Создан hackathon_income_test.csv с {n_test} записями")


if __name__ == "__main__":
    create_test_csv_files()