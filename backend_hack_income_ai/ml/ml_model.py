import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import KFold, StratifiedKFold
from sklearn.preprocessing import LabelEncoder, QuantileTransformer
from sklearn.cluster import KMeans
import lightgbm as lgb
import xgboost as xgb
from catboost import CatBoostRegressor, Pool
import shap
import warnings

warnings.filterwarnings('ignore')


def load_data():
    train_df = pd.read_csv('hackathon_income_train.csv', decimal=',', sep=';')
    test_df = pd.read_csv('hackathon_income_test.csv', decimal=',', sep=';')

    print(f"Train shape: {train_df.shape}")
    print(f"Test shape: {test_df.shape}")

    exclude_cols = ['id', 'dt', 'gender', 'adminarea', 'city_smart_name', 'addrref',
                    'period_last_act_ad', 'dp_ewb_last_employment_position',
                    'dp_ewb_last_organization']

    for col in train_df.columns:
        if col not in exclude_cols:
            train_df[col] = pd.to_numeric(train_df[col], errors='coerce')

    for col in test_df.columns:
        if col not in exclude_cols:
            test_df[col] = pd.to_numeric(test_df[col], errors='coerce')

    print(f"\nTarget статистика:")
    print(train_df['target'].describe())

    return train_df, test_df


def weighted_mean_absolute_error(y_true, y_pred, weights):
    return (weights * np.abs(y_true - y_pred)).mean()


def advanced_feature_engineering(train_df, test_df):
    train_df['is_train'] = 1
    test_df['is_train'] = 0
    df = pd.concat([train_df, test_df], axis=0, ignore_index=True)

    numeric_cols = df.select_dtypes(include=['object']).columns
    exclude_convert = ['gender', 'adminarea', 'city_smart_name', 'addrref',
                       'period_last_act_ad', 'dp_ewb_last_employment_position',
                       'dp_ewb_last_organization', 'dt', 'id']

    for col in numeric_cols:
        if col not in exclude_convert:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    salary_cols = ['salary_6to12m_avg', 'dp_ils_avg_salary_1y', 'dp_ils_avg_salary_2y',
                   'dp_ils_avg_salary_3y', 'incomeValue']

    available_salary = [col for col in salary_cols if col in df.columns]
    if len(available_salary) > 0:
        df['salary_weighted_avg'] = (
                df['salary_6to12m_avg'].fillna(0) * 0.4 +
                df.get('dp_ils_avg_salary_1y', 0).fillna(0) * 0.3 +
                df.get('dp_ils_avg_salary_2y', 0).fillna(0) * 0.2 +
                df.get('dp_ils_avg_salary_3y', 0).fillna(0) * 0.1
        )

        df['salary_consistency'] = df[available_salary].std(axis=1) / (df[available_salary].mean(axis=1) + 1)
        df['salary_trend'] = (
                                     df.get('dp_ils_avg_salary_1y', 0) - df.get('dp_ils_avg_salary_3y', 0)
                             ) / (df.get('dp_ils_avg_salary_3y', 0) + 1)

    if 'turn_cur_cr_avg_v2' in df.columns and 'turn_cur_db_avg_v2' in df.columns:
        df['net_cash_flow'] = df['turn_cur_cr_avg_v2'] - df['turn_cur_db_avg_v2']
        df['cash_flow_ratio'] = df['turn_cur_cr_avg_v2'] / (df['turn_cur_db_avg_v2'] + 1)
        df['savings_ratio'] = df['net_cash_flow'] / (df['turn_cur_cr_avg_v2'] + 1)

    credit_limit_cols = ['hdb_bki_total_max_limit', 'hdb_bki_total_cc_max_limit',
                         'hdb_bki_total_pil_max_limit', 'hdb_bki_total_ip_max_limit']

    available_credit_limits = [col for col in credit_limit_cols if col in df.columns]
    if len(available_credit_limits) > 0:
        df['total_credit_utilization'] = df.get('hdb_outstand_sum', 0) / (df[available_credit_limits].sum(axis=1) + 1)
        df['credit_limit_utilization_rate'] = df.get('hdb_outstand_sum', 0) / (df['hdb_bki_total_max_limit'] + 1)

    if 'mob_cnt_days' in df.columns and 'mob_cover_days' in df.columns:
        df['mobile_engagement_intensity'] = df['mob_cnt_days'] / (df['mob_cover_days'] + 1)
        df['high_mobile_user'] = (df['mobile_engagement_intensity'] > 0.7).astype(int)

    if 'adminarea' in df.columns and 'per_capita_income_rur_amt' in df.columns:
        le = LabelEncoder()
        df['adminarea_encoded'] = le.fit_transform(df['adminarea'].fillna('Unknown'))
        df['income_vs_region'] = df['salary_6to12m_avg'] / (df['per_capita_income_rur_amt'] + 1)

    if 'dt' in df.columns:
        df['dt'] = pd.to_datetime(df['dt'])
        df['month'] = df['dt'].dt.month
        df['quarter'] = df['dt'].dt.quarter
        df['is_year_end'] = df['month'].isin([12, 1]).astype(int)

    if all(col in df.columns for col in ['age', 'salary_6to12m_avg', 'curr_rur_amt_cm_avg']):
        df['financial_maturity_score'] = (
                np.log1p(df['salary_6to12m_avg']) * 0.4 +
                np.log1p(df['curr_rur_amt_cm_avg']) * 0.3 +
                (df['age'] / 100) * 0.3
        )

        df['savings_to_income_ratio'] = df['curr_rur_amt_cm_avg'] / (df['salary_6to12m_avg'] + 1)
        df['age_income_interaction'] = df['age'] * np.log1p(df['salary_6to12m_avg'])

    spending_cols = {
        'essential': ['avg_by_category__amount__sum__cashflowcategory_name__supermarkety',
                      'avg_by_category__amount__sum__cashflowcategory_name__gipermarkety',
                      'avg_by_category__amount__sum__cashflowcategory_name__produkty'],
        'lifestyle': ['avg_by_category__amount__sum__cashflowcategory_name__kafe',
                      'avg_6m_restaurants', 'avg_by_category__amount__sum__cashflowcategory_name__oteli'],
        'luxury': ['avg_by_category__amount__sum__cashflowcategory_name__odezhda',
                   'avg_by_category__amount__sum__cashflowcategory_name__kosmetika',
                   'avg_6m_clothing']
    }

    for category, cols in spending_cols.items():
        available = [col for col in cols if col in df.columns]
        if len(available) > 0:
            df[f'{category}_spending_total'] = df[available].sum(axis=1)
            if 'turn_cur_db_avg_v2' in df.columns:
                df[f'{category}_spending_ratio'] = df[f'{category}_spending_total'] / (df['turn_cur_db_avg_v2'] + 1)


    turnover_cols = ['turn_cur_cr_avg_v2', 'turn_cur_cr_max_v2', 'turn_cur_cr_min_v2']
    if all(col in df.columns for col in turnover_cols):
        df['turnover_stability'] = 1 - (df['turn_cur_cr_max_v2'] - df['turn_cur_cr_min_v2']) / (
                    df['turn_cur_cr_avg_v2'] + 1)
        df['turnover_volatility'] = df[turnover_cols].std(axis=1) / (df[turnover_cols].mean(axis=1) + 1)

    cluster_features = ['salary_6to12m_avg', 'age', 'turn_cur_cr_avg_v2',
                        'curr_rur_amt_cm_avg', 'hdb_bki_total_max_limit', 'total_credit_utilization']

    available_cluster = [col for col in cluster_features if col in df.columns]

    if len(available_cluster) >= 4:
        from sklearn.preprocessing import StandardScaler
        from sklearn.cluster import KMeans

        cluster_data = df[available_cluster].fillna(0)

        Q1 = cluster_data.quantile(0.25)
        Q3 = cluster_data.quantile(0.75)
        IQR = Q3 - Q1
        cluster_data = cluster_data[~((cluster_data < (Q1 - 1.5 * IQR)) |
                                      (cluster_data > (Q3 + 1.5 * IQR))).any(axis=1)]

        if len(cluster_data) > 100:
            scaler = StandardScaler()
            cluster_scaled = scaler.fit_transform(cluster_data)

            kmeans = KMeans(n_clusters=6, random_state=42, n_init=20)
            cluster_labels = kmeans.fit_predict(cluster_scaled)

            df_temp = df.loc[cluster_data.index].copy()
            df_temp['advanced_client_cluster'] = cluster_labels
            df = df.merge(df_temp[['advanced_client_cluster']], left_index=True, right_index=True, how='left')
            df['advanced_client_cluster'] = df['advanced_client_cluster'].fillna(-1)

    categorical_features = ['gender', 'adminarea']
    for col in categorical_features:
        if col in df.columns:
            mode_val = df[col].mode()[0] if len(df[col].mode()) > 0 else 'Unknown'
            df[col] = df[col].fillna(mode_val)

            freq_encoding = df[col].value_counts(normalize=True)
            df[f'{col}_freq'] = df[col].map(freq_encoding)

            le = LabelEncoder()
            df[col] = le.fit_transform(df[col].astype(str))

    key_features = ['salary_6to12m_avg', 'turn_cur_cr_avg_v2', 'curr_rur_amt_cm_avg', 'age', 'hdb_bki_total_max_limit']

    for feat in key_features:
        if feat in df.columns:
            df[f'{feat}_percentile'] = df[feat].rank(pct=True)
            df[f'{feat}_log1p'] = np.log1p(df[feat].fillna(0))
            df[f'{feat}_boxcox'] = df[feat].fillna(0)
            min_val = df[feat].min()
            if min_val <= 0:
                shift = abs(min_val) + 1
                df[f'{feat}_power2'] = (df[feat] + shift) ** 2
            else:
                df[f'{feat}_power2'] = df[feat] ** 2

    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        if df[col].isnull().sum() > 0:
            if col in key_features:
                df[col].fillna(df[col].median(), inplace=True)
            else:
                df[col].fillna(0, inplace=True)

    cols_to_drop = []
    for col in df.columns:
        if df[col].dtype == 'object' and col not in ['id', 'dt', 'is_train']:
            cols_to_drop.append(col)

        elif df[col].isnull().sum() / len(df) > 0.8:
            cols_to_drop.append(col)

    if cols_to_drop:
        print(f"Удаляем колонки: {cols_to_drop}")
        df = df.drop(cols_to_drop, axis=1)

    train_processed = df[df['is_train'] == 1].drop('is_train', axis=1).reset_index(drop=True)
    test_processed = df[df['is_train'] == 0].drop('is_train', axis=1).reset_index(drop=True)

    print(f"После улучшенной обработки - Train: {train_processed.shape}, Test: {test_processed.shape}")

    return train_processed, test_processed


def train_lgb_model(X_train, y_train, w_train, X_val, y_val, w_val):
    """Улучшенный LightGBM с оптимизированными параметрами"""

    params = {
        'objective': 'regression',
        'metric': 'mae',
        'boosting_type': 'gbdt',
        'num_leaves': 127,
        'learning_rate': 0.02,
        'feature_fraction': 0.7,
        'bagging_fraction': 0.8,
        'bagging_freq': 10,
        'max_depth': -1,
        'min_child_samples': 30,
        'min_child_weight': 0.001,
        'reg_alpha': 0.3,
        'reg_lambda': 0.5,
        'min_split_gain': 0.01,
        'verbose': -1,
        'random_state': 42
    }

    train_data = lgb.Dataset(X_train, label=y_train, weight=w_train, free_raw_data=False)
    val_data = lgb.Dataset(X_val, label=y_val, weight=w_val, reference=train_data, free_raw_data=False)

    model = lgb.train(
        params,
        train_data,
        num_boost_round=3000,
        valid_sets=[val_data],
        callbacks=[
            lgb.early_stopping(stopping_rounds=150, verbose=False),
            lgb.log_evaluation(period=0)
        ]
    )

    return model


def train_xgb_model(X_train, y_train, w_train, X_val, y_val, w_val):
    """Улучшенный XGBoost с оптимизированными параметрами"""

    params = {
        'objective': 'reg:absoluteerror',
        'eval_metric': 'mae',
        'max_depth': 8,
        'learning_rate': 0.02,
        'subsample': 0.8,
        'colsample_bytree': 0.7,
        'colsample_bylevel': 0.7,
        'reg_alpha': 0.3,
        'reg_lambda': 0.7,
        'gamma': 0.1,
        'min_child_weight': 3,
        'tree_method': 'hist',
        'random_state': 42
    }

    dtrain = xgb.DMatrix(X_train, label=y_train, weight=w_train)
    dval = xgb.DMatrix(X_val, label=y_val, weight=w_val)

    model = xgb.train(
        params,
        dtrain,
        num_boost_round=3000,
        evals=[(dval, 'val')],
        early_stopping_rounds=150,
        verbose_eval=0
    )

    return model

def train_xgb_model(X_train, y_train, w_train, X_val, y_val, w_val):
    """XGBoost модель"""

    params = {
        'objective': 'reg:absoluteerror',
        'eval_metric': 'mae',
        'max_depth': 7,
        'learning_rate': 0.03,
        'subsample': 0.8,
        'colsample_bytree': 0.8,
        'reg_alpha': 0.1,
        'reg_lambda': 0.1,
        'tree_method': 'hist',
        'random_state': 42
    }

    dtrain = xgb.DMatrix(X_train, label=y_train, weight=w_train)
    dval = xgb.DMatrix(X_val, label=y_val, weight=w_val)

    model = xgb.train(
        params,
        dtrain,
        num_boost_round=2000,
        evals=[(dval, 'val')],
        early_stopping_rounds=100,
        verbose_eval=0
    )

    return model


def train_catboost_model(X_train, y_train, w_train, X_val, y_val, w_val):
    """CatBoost модель"""

    model = CatBoostRegressor(
        iterations=2000,
        learning_rate=0.03,
        depth=8,
        l2_leaf_reg=3,
        loss_function='MAE',
        eval_metric='MAE',
        random_seed=42,
        verbose=0,
        early_stopping_rounds=100
    )

    train_pool = Pool(X_train, y_train, weight=w_train)
    val_pool = Pool(X_val, y_val, weight=w_val)

    model.fit(train_pool, eval_set=val_pool)

    return model


def train_ensemble_models(train_df, n_splits=5):
    """Обучение ансамбля из трех моделей"""

    feature_cols = [col for col in train_df.columns
                    if col not in ['id', 'dt', 'target', 'w']]

    X = train_df[feature_cols]
    y = train_df['target']
    weights = train_df['w']

    print(f"Количество признаков: {len(feature_cols)}")

    kf = KFold(n_splits=n_splits, shuffle=True, random_state=42)

    lgb_models, xgb_models, cat_models = [], [], []
    lgb_oof = np.zeros(len(train_df))
    xgb_oof = np.zeros(len(train_df))
    cat_oof = np.zeros(len(train_df))

    for fold, (train_idx, val_idx) in enumerate(kf.split(X)):
        print(f"\n{'=' * 50}")
        print(f"Fold {fold + 1}/{n_splits}")
        print(f"{'=' * 50}")

        X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
        y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]
        w_train, w_val = weights.iloc[train_idx], weights.iloc[val_idx]


        print("Обучение LightGBM...")
        lgb_model = train_lgb_model(X_train, y_train, w_train, X_val, y_val, w_val)
        lgb_oof[val_idx] = lgb_model.predict(X_val, num_iteration=lgb_model.best_iteration)
        lgb_models.append(lgb_model)


        print("Обучение XGBoost...")
        xgb_model = train_xgb_model(X_train, y_train, w_train, X_val, y_val, w_val)
        dval = xgb.DMatrix(X_val)
        xgb_oof[val_idx] = xgb_model.predict(dval)
        xgb_models.append(xgb_model)


        print("Обучение CatBoost...")
        cat_model = train_catboost_model(X_train, y_train, w_train, X_val, y_val, w_val)
        cat_oof[val_idx] = cat_model.predict(X_val)
        cat_models.append(cat_model)


        lgb_wmae = weighted_mean_absolute_error(y_val, lgb_oof[val_idx], w_val)
        xgb_wmae = weighted_mean_absolute_error(y_val, xgb_oof[val_idx], w_val)
        cat_wmae = weighted_mean_absolute_error(y_val, cat_oof[val_idx], w_val)

        print(f"\nWMAE на валидации:")
        print(f"  LightGBM: {lgb_wmae:.2f}")
        print(f"  XGBoost:  {xgb_wmae:.2f}")
        print(f"  CatBoost: {cat_wmae:.2f}")

    print(f"\n{'=' * 60}")
    print("ИТОГОВЫЕ МЕТРИКИ:")
    print(f"{'=' * 60}")

    lgb_overall = weighted_mean_absolute_error(y, lgb_oof, weights)
    xgb_overall = weighted_mean_absolute_error(y, xgb_oof, weights)
    cat_overall = weighted_mean_absolute_error(y, cat_oof, weights)

    print(f"LightGBM WMAE: {lgb_overall:.2f}")
    print(f"XGBoost WMAE:  {xgb_overall:.2f}")
    print(f"CatBoost WMAE: {cat_overall:.2f}")

    from scipy.optimize import minimize

    def ensemble_wmae(weights_ens):
        pred = weights_ens[0] * lgb_oof + weights_ens[1] * xgb_oof + weights_ens[2] * cat_oof
        return weighted_mean_absolute_error(y, pred, weights)

    result = minimize(
        ensemble_wmae,
        x0=[1 / 3, 1 / 3, 1 / 3],
        bounds=[(0, 1), (0, 1), (0, 1)],
        constraints={'type': 'eq', 'fun': lambda w: np.sum(w) - 1}
    )

    best_weights = result.x
    ensemble_oof = best_weights[0] * lgb_oof + best_weights[1] * xgb_oof + best_weights[2] * cat_oof
    ensemble_wmae = weighted_mean_absolute_error(y, ensemble_oof, weights)

    print(f"\nОптимальные веса ансамбля:")
    print(f"  LightGBM: {best_weights[0]:.3f}")
    print(f"  XGBoost:  {best_weights[1]:.3f}")
    print(f"  CatBoost: {best_weights[2]:.3f}")
    print(f"\nАнсамбль WMAE: {ensemble_wmae:.2f}")
    print(f"{'=' * 60}")

    return {
        'lgb': lgb_models,
        'xgb': xgb_models,
        'cat': cat_models,
        'weights': best_weights,
        'feature_cols': feature_cols
    }


def feature_selection(train_df, test_df, target_col='target', n_features=200):
    from sklearn.feature_selection import SelectKBest, f_regression

    X = train_df.drop(columns=[target_col, 'id', 'dt', 'w'], errors='ignore')
    y = train_df[target_col]

    selector = SelectKBest(score_func=f_regression, k=min(n_features, X.shape[1]))
    X_selected = selector.fit_transform(X, y)

    selected_features = X.columns[selector.get_support()].tolist()

    keep_cols = [target_col, 'id', 'dt', 'w'] if target_col in train_df.columns else ['id', 'dt']
    train_selected = train_df[selected_features + keep_cols]
    test_selected = test_df[selected_features + [col for col in keep_cols if col in test_df.columns]]

    print(f"После feature selection: {train_selected.shape}, Test: {test_selected.shape}")

    return train_selected, test_selected

def make_ensemble_predictions(models_dict, test_df):
    X_test = test_df[models_dict['feature_cols']]

    lgb_preds = np.zeros(len(test_df))
    for model in models_dict['lgb']:
        lgb_preds += model.predict(X_test, num_iteration=model.best_iteration)
    lgb_preds /= len(models_dict['lgb'])

    xgb_preds = np.zeros(len(test_df))
    dtest = xgb.DMatrix(X_test)
    for model in models_dict['xgb']:
        xgb_preds += model.predict(dtest)
    xgb_preds /= len(models_dict['xgb'])

    cat_preds = np.zeros(len(test_df))
    for model in models_dict['cat']:
        cat_preds += model.predict(X_test)
    cat_preds /= len(models_dict['cat'])

    weights = models_dict['weights']
    final_preds = weights[0] * lgb_preds + weights[1] * xgb_preds + weights[2] * cat_preds

    final_preds = np.clip(final_preds, 20000, 1500000)

    return final_preds


def main():
    print("\n1. Загрузка данных...")
    train_df, test_df = load_data()

    print("\n2. Расширенный Feature Engineering...")
    train_processed, test_processed = advanced_feature_engineering(train_df, test_df)

    print("\n3. Feature Selection...")
    train_selected, test_selected = feature_selection(train_processed, test_processed, n_features=150)

    print("\n4. Обучение улучшенного ансамбля...")
    models_dict = train_ensemble_models(train_selected, n_splits=5)

    print("\n5. Предсказания на тесте...")
    predictions = make_ensemble_predictions(models_dict, test_selected)

    predictions = np.clip(predictions, 20000, 1500000)

    submission = pd.DataFrame({
        'id': test_df['id'],
        'target': predictions
    })
    submission.set_index('id').to_csv('improved_submission.csv', decimal='.', sep=',')

    print("\n" + "=" * 60)
    print("УЛУЧШЕННАЯ МОДЕЛЬ ГОТОВА!")
    print(f"Средний доход:  {predictions.mean():.2f}")
    print(f"Медиана дохода: {np.median(predictions):.2f}")
    print(f"Диапазон:       {predictions.min():.2f} - {predictions.max():.2f}")
    print("=" * 60)

    return models_dict, submission

if __name__ == "__main__":
    models_dict, submission = main()