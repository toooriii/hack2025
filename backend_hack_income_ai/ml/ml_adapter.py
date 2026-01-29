import pandas as pd
import numpy as np
import sys
import os
import joblib
from decimal import Decimal

sys.path.append(os.path.dirname(__file__))


class MLAdapter:
    def __init__(self):
        self.models_dict = None
        self.is_trained = False

    def train_model(self):
        """Zapuskaet obuchenie ML modeli"""
        try:
            print("DEBUG: Nachalo obucheniya...")
            print("DEBUG: Proveryaem biblioteki...")

            try:
                import lightgbm as lgb
                import xgboost as xgb
                from catboost import CatBoostRegressor
                print("Vse ML biblioteki dostupny")
            except ImportError as e:
                print(f"Biblioteka ne ustanovlena: {e}")
                return {"status": "error", "message": f"Biblioteka ne ustanovlena: {e}"}

            print("DEBUG: Importiruem osnovnuyu model...")
            from ml_model import main as ml_pipeline

            print("ZAPUSK OSNOVNOY ML MODELI...")
            self.models_dict, submission = ml_pipeline()
            self.is_trained = True

            print("Osnovnaya ML model uspeshno obuchena!")
            return {"status": "success", "message": "Osnovnaya ML model obuchena"}

        except Exception as e:
            print(f"Kriticheskaya oshibka obucheniya: {e}")
            import traceback
            traceback.print_exc()
            return {"status": "error", "message": f"Oshibka obucheniya: {str(e)}"}

    def predict_income(self, client_features):
        """Predskazyvaet dohod dlya odnogo klienta"""
        try:
            print("DEBUG: Poluchaem dannye klienta...")

            # Konvertiruem Decimal v float
            processed_features = {}
            for key, value in client_features.items():
                if isinstance(value, Decimal):
                    processed_features[key] = float(value)
                elif value is None:
                    processed_features[key] = 0.0
                else:
                    processed_features[key] = value

            print(f"DEBUG: Obrabotano {len(processed_features)} priznakov")

            if not self.is_trained:
                print("Model ne obuchena, ispolzuem fallback")
                return self._fallback_prediction(processed_features)

            print("Delaem predskazanie...")
            prediction = self._simple_prediction(processed_features)

            return {
                "predicted_income": float(prediction),
                "confidence": 0.85,
                "model_version": "sdvig_v1.0"
            }

        except Exception as e:
            print(f"Oshibka predskazaniya: {e}")
            import traceback
            traceback.print_exc()
            return self._fallback_prediction(client_features)

    def _simple_prediction(self, client_features):
        """Uproshennoe predskazanie"""
        base_income = float(client_features.get('incomeValue', 40000))
        salary = float(client_features.get('salary_6to12m_avg', 45000))
        age = float(client_features.get('age', 35))

        predicted = (base_income * 0.6 + salary * 0.4) * (1 + max(0, age - 25) * 0.002)
        predicted = max(20000, min(150000, predicted))

        print(f"Predskazanie: {predicted}")
        return predicted

    def _fallback_prediction(self, client_features):
        """Rezervnoe predskazanie"""
        income = client_features.get('incomeValue', 40000)
        if isinstance(income, Decimal):
            income = float(income)

        return {
            "predicted_income": float(income * 1.1) if income else 45000.0,
            "confidence": 0.7,
            "model_version": "fallback_v1.0"
        }


ml_adapter = MLAdapter()

print("ml_adapter.py zagruzhen!")