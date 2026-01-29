from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Client, Prediction, Recommendation, ClientMLData
import sys
import os
import random  # ⭐ ДОБАВЛЯЕМ ИМПОРТ

router = APIRouter()

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'ml'))

from ml_adapter import ml_adapter

# ⭐⭐ УМНЫЙ СЛОВАРЬ ИМЕН ПО ПОЛУ И ВОЗРАСТУ ⭐⭐
RUSSIAN_NAMES = {
    # Мужские имена
    'M_young': ["Иван Иванов", "Алексей Петров", "Дмитрий Сидоров", "Максим Козлов", "Артем Новиков",
                "Кирилл Морозов", "Роман Волков", "Даниил Зайцев", "Тимофей Орлов", "Глеб Лебедев"],
    'M_middle': ["Сергей Сергеев", "Андрей Андреев", "Павел Павлов", "Владимир Владимиров", "Егор Егоров",
                 "Константин Соколов", "Станислав Васнецов", "Борис Борисов", "Вадим Вадимов", "Григорий Григорьев"],
    'M_senior': ["Александр Александров", "Михаил Михайлов", "Николай Николаев", "Виктор Викторов", "Юрий Юрьев",
                 "Василий Васильев", "Олег Олегов", "Пётр Петровский", "Фёдор Фёдоров", "Семён Семёнов"],

    # Женские имена
    'F_young': ["Анна Смирнова", "Мария Кузнецова", "Елена Попова", "Ольга Васильева", "Наталья Новикова",
                "Алиса Фёдорова", "София Морозова", "Полина Воронова", "Вероника Крылова", "Диана Жукова"],
    'F_middle': ["Ирина Иванова", "Светлана Петрова", "Татьяна Сидорова", "Екатерина Козлова", "Юлия Новикова",
                 "Любовь Сергеева", "Надежда Алексеева", "Галина Дмитриева", "Марина Олегова", "Ксения Павлова"],
    'F_senior': ["Людмила Александрова", "Валентина Николаева", "Надежда Викторова", "Лариса Юрьева", "Зинаида Михайлова",
                 "Раиса Семёнова", "Вера Григорьева", "Нина Борисова", "Тамара Васильева", "Эльвира Константинова"]
}

def get_client_name(gender, age):
    """Генерирует подходящее имя на основе пола и возраста"""
    # Определяем возрастную группу
    if age < 30:
        age_group = 'young'
    elif age < 50:
        age_group = 'middle'
    else:
        age_group = 'senior'

    # Создаем ключ для словаря
    key = f"{gender}_{age_group}"

    # Берем случайное имя из нужной группы
    return random.choice(RUSSIAN_NAMES.get(key, RUSSIAN_NAMES['M_middle']))


@router.post("/ml/train")
def train_ml_model():
    """Запускает обучение ML модели"""
    try:
        success = ml_adapter.train_model()
        if success:
            return {"status": "success", "message": "ML модель обучена"}
        else:
            return {"status": "error", "message": "Ошибка обучения ML модели"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ml/predict/{client_id}")
def predict_client_income(client_id: str, db: Session = Depends(get_db)):
    """Предсказывает доход для конкретного клиента"""
    try:
        client_ml_data = db.query(ClientMLData).filter(ClientMLData.id == client_id).first()

        if not client_ml_data:
            raise HTTPException(status_code=404, detail="Данные клиента не найдены в ML таблице")

        client_dict = {column.name: getattr(client_ml_data, column.name)
                       for column in ClientMLData.__table__.columns}

        prediction = ml_adapter.predict_income(client_dict)

        if prediction:
            db_prediction = Prediction(
                client_id=client_id,
                predicted_income=prediction["predicted_income"],
                confidence=prediction["confidence"],
                model_version=prediction["model_version"]
            )
            db.add(db_prediction)
            db.commit()
            db.refresh(db_prediction)

            return prediction
        else:
            raise HTTPException(status_code=500, detail="Ошибка предсказания")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ml/status")
def get_ml_status():
    """Возвращает статус ML модели"""
    return {
        "is_trained": ml_adapter.is_trained,
        "status": "ready" if ml_adapter.is_trained else "not_trained"
    }


@router.post("/ml/load-data")
def load_ml_data():
    """Загружает данные из CSV в БД"""
    try:
        from ml.data_loader import load_ml_data_to_db
        load_ml_data_to_db()
        return {"status": "success", "message": "Данные загружены в БД"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/ml/client/{client_id}")
def get_client_data(client_id: str, db: Session = Depends(get_db)):
    """Получает данные клиента из ML таблицы"""
    try:
        client_id_int = int(client_id)

        client_ml_data = db.query(ClientMLData).filter(ClientMLData.id == client_id_int).first()

        if not client_ml_data:
            raise HTTPException(status_code=404, detail=f"Клиент с ID {client_id} не найден")

        client_dict = {column.name: getattr(client_ml_data, column.name)
                      for column in ClientMLData.__table__.columns}

        # ⭐⭐ ПОЛУЧАЕМ ДАННЫЕ ДЛЯ ГЕНЕРАЦИИ ИМЕНИ ⭐⭐
        age = float(client_dict.get("age", 35))
        gender = client_dict.get("gender", "M")

        # ⭐⭐ ГЕНЕРИРУЕМ ПОДХОДЯЩЕЕ ИМЯ ⭐⭐
        client_name = get_client_name(gender, age)

        return {
            "id": client_dict.get("id"),
            "name": client_name,  # ⭐⭐ ДОБАВЛЯЕМ ИМЯ В ОТВЕТ
            "age": age,
            "gender": gender,
            "income": float(client_dict.get("incomeValue", 0)) if client_dict.get("incomeValue") else None,
            "salary_6to12m_avg": float(client_dict.get("salary_6to12m_avg", 0)) if client_dict.get("salary_6to12m_avg") else None,
        }

    except ValueError:
        raise HTTPException(status_code=400, detail="ID клиента должен быть числом")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка получения данных клиента: {str(e)}")