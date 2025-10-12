#!/usr/bin/env python3
"""
Спрощена версія MLflow Experiments Script для тестування
"""

import os
import sys
import time
import logging
import mlflow
import mlflow.sklearn
import pandas as pd
import numpy as np
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, log_loss
import joblib
from datetime import datetime

# Налаштування логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Конфігурація
MLFLOW_TRACKING_URI = os.getenv('MLFLOW_TRACKING_URI', 'http://localhost:5000')
EXPERIMENT_NAME = 'iris_classification_demo'

# Параметри для експериментів (спрощені)
EXPERIMENT_PARAMS = [
    {'n_estimators': 10, 'max_depth': 3},
    {'n_estimators': 20, 'max_depth': 5},
    {'n_estimators': 30, 'max_depth': 7},
]

def setup_mlflow():
    """Налаштування MLflow"""
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    
    # Створення або отримання експерименту
    try:
        experiment_id = mlflow.create_experiment(EXPERIMENT_NAME)
        logger.info(f"Створено новий експеримент: {EXPERIMENT_NAME}")
    except mlflow.exceptions.MlflowException:
        experiment = mlflow.get_experiment_by_name(EXPERIMENT_NAME)
        experiment_id = experiment.experiment_id
        logger.info(f"Використовується існуючий експеримент: {EXPERIMENT_NAME}")
    
    mlflow.set_experiment(EXPERIMENT_NAME)
    return experiment_id

def load_and_prepare_data():
    """Завантаження та підготовка даних"""
    logger.info("Завантаження датасету Iris...")
    iris = load_iris()
    X, y = iris.data, iris.target
    
    # Розділення на тренувальний та тестовий набори
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    logger.info(f"Розмір тренувального набору: {X_train.shape}")
    logger.info(f"Розмір тестового набору: {X_test.shape}")
    
    return X_train, X_test, y_train, y_test

def train_model(X_train, y_train, params):
    """Тренування моделі з заданими параметрами"""
    logger.info(f"Тренування моделі з параметрами: {params}")
    
    model = RandomForestClassifier(
        n_estimators=params['n_estimators'],
        max_depth=params['max_depth'],
        random_state=42
    )
    
    start_time = time.time()
    model.fit(X_train, y_train)
    training_time = time.time() - start_time
    
    return model, training_time

def evaluate_model(model, X_test, y_test):
    """Оцінка моделі"""
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)
    
    accuracy = accuracy_score(y_test, y_pred)
    loss = log_loss(y_test, y_pred_proba)
    
    return accuracy, loss

def run_experiment(params, X_train, X_test, y_train, y_test):
    """Запуск одного експерименту"""
    with mlflow.start_run() as run:
        run_id = run.info.run_id
        logger.info(f"Початок експерименту з run_id: {run_id}")
        
        # Логування параметрів
        mlflow.log_params(params)
        
        # Тренування моделі
        model, training_time = train_model(X_train, y_train, params)
        
        # Оцінка моделі
        accuracy, loss = evaluate_model(model, X_test, y_test)
        
        # Логування метрик
        mlflow.log_metric("accuracy", accuracy)
        mlflow.log_metric("loss", loss)
        mlflow.log_metric("training_time", training_time)
        
        # Збереження моделі як артефакт
        mlflow.sklearn.log_model(
            model,
            "model",
            registered_model_name=f"iris_classifier_{run_id[:8]}"
        )
        
        logger.info(f"Експеримент завершено. Accuracy: {accuracy:.4f}, Loss: {loss:.4f}")
        
        return {
            'run_id': run_id,
            'accuracy': accuracy,
            'loss': loss,
            'model': model,
            'params': params
        }

def find_best_model(experiment_results):
    """Знаходження найкращої моделі"""
    best_result = max(experiment_results, key=lambda x: x['accuracy'])
    logger.info(f"Найкраща модель: run_id={best_result['run_id']}, accuracy={best_result['accuracy']:.4f}")
    return best_result

def save_best_model(best_result):
    """Збереження найкращої моделі локально"""
    os.makedirs('../best_model', exist_ok=True)
    
    # Збереження моделі
    model_path = '../best_model/best_model.pkl'
    joblib.dump(best_result['model'], model_path)
    
    # Збереження метаданих
    metadata = {
        'run_id': best_result['run_id'],
        'accuracy': best_result['accuracy'],
        'loss': best_result['loss'],
        'params': best_result['params'],
        'timestamp': datetime.now().isoformat()
    }
    
    import json
    with open('../best_model/metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)
    
    logger.info(f"Найкраща модель збережена в {model_path}")

def main():
    """Головна функція"""
    logger.info("Початок MLflow експериментів (демо версія)")
    
    try:
        # Налаштування MLflow
        experiment_id = setup_mlflow()
        
        # Завантаження даних
        X_train, X_test, y_train, y_test = load_and_prepare_data()
        
        # Запуск експериментів
        experiment_results = []
        for i, params in enumerate(EXPERIMENT_PARAMS, 1):
            logger.info(f"Запуск експерименту {i}/{len(EXPERIMENT_PARAMS)}")
            result = run_experiment(params, X_train, X_test, y_train, y_test)
            experiment_results.append(result)
            
            # Невелика пауза між експериментами
            time.sleep(1)
        
        # Знаходження найкращої моделі
        best_result = find_best_model(experiment_results)
        
        # Збереження найкращої моделі
        save_best_model(best_result)
        
        # Підсумок
        logger.info("=" * 50)
        logger.info("ПІДСУМОК ЕКСПЕРИМЕНТІВ:")
        logger.info(f"Всього експериментів: {len(experiment_results)}")
        logger.info(f"Найкраща точність: {best_result['accuracy']:.4f}")
        logger.info(f"Run ID найкращої моделі: {best_result['run_id']}")
        logger.info(f"MLflow UI: {MLFLOW_TRACKING_URI}")
        logger.info("=" * 50)
        
    except Exception as e:
        logger.error(f"Помилка під час виконання експериментів: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
