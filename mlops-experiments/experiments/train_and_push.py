#!/usr/bin/env python3
"""
MLflow Experiments Script з PushGateway інтеграцією

Цей скрипт проводить серії експериментів з різними параметрами,
логуючи результати в MLflow та відправляючи метрики в Prometheus PushGateway.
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
from prometheus_client import CollectorRegistry, Gauge, push_to_gateway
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
PUSHGATEWAY_URL = os.getenv('PUSHGATEWAY_URL', 'http://localhost:9091')
EXPERIMENT_NAME = 'iris_classification_experiments'

# Параметри для експериментів
EXPERIMENT_PARAMS = [
    {'learning_rate': 0.01, 'epochs': 50, 'n_estimators': 10, 'max_depth': 3},
    {'learning_rate': 0.05, 'epochs': 100, 'n_estimators': 20, 'max_depth': 5},
    {'learning_rate': 0.1, 'epochs': 150, 'n_estimators': 30, 'max_depth': 7},
    {'learning_rate': 0.15, 'epochs': 200, 'n_estimators': 40, 'max_depth': 10},
    {'learning_rate': 0.2, 'epochs': 250, 'n_estimators': 50, 'max_depth': 15},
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
    
    # Використовуємо RandomForestClassifier (адаптуємо параметри)
    model = RandomForestClassifier(
        n_estimators=params['n_estimators'],
        max_depth=params['max_depth'],
        random_state=42
    )
    
    # Симуляція тренування з epochs (для демонстрації)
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

def push_metrics_to_gateway(run_id, accuracy, loss, params):
    """Відправка метрик в Prometheus PushGateway"""
    try:
        registry = CollectorRegistry()
        
        # Створення метрик
        accuracy_gauge = Gauge(
            'mlflow_accuracy',
            'MLflow experiment accuracy',
            ['run_id', 'learning_rate', 'epochs', 'n_estimators', 'max_depth'],
            registry=registry
        )
        
        loss_gauge = Gauge(
            'mlflow_loss',
            'MLflow experiment loss',
            ['run_id', 'learning_rate', 'epochs', 'n_estimators', 'max_depth'],
            registry=registry
        )
        
        # Встановлення значень метрик
        accuracy_gauge.labels(
            run_id=run_id,
            learning_rate=str(params['learning_rate']),
            epochs=str(params['epochs']),
            n_estimators=str(params['n_estimators']),
            max_depth=str(params['max_depth'])
        ).set(accuracy)
        
        loss_gauge.labels(
            run_id=run_id,
            learning_rate=str(params['learning_rate']),
            epochs=str(params['epochs']),
            n_estimators=str(params['n_estimators']),
            max_depth=str(params['max_depth'])
        ).set(loss)
        
        # Відправка в PushGateway
        push_to_gateway(
            gateway=PUSHGATEWAY_URL,
            job='mlflow_experiments',
            registry=registry
        )
        
        logger.info(f"Метрики відправлено в PushGateway для run_id: {run_id}")
        
    except Exception as e:
        logger.error(f"Помилка при відправці метрик в PushGateway: {e}")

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
        
        # Відправка метрик в PushGateway
        push_metrics_to_gateway(run_id, accuracy, loss, params)
        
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
    os.makedirs('best_model', exist_ok=True)
    
    # Збереження моделі
    model_path = 'best_model/best_model.pkl'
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
    with open('best_model/metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)
    
    logger.info(f"Найкраща модель збережена в {model_path}")

def main():
    """Головна функція"""
    logger.info("Початок MLflow експериментів з PushGateway інтеграцією")
    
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
            time.sleep(2)
        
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
        logger.info(f"PushGateway: {PUSHGATEWAY_URL}")
        logger.info("=" * 50)
        
    except Exception as e:
        logger.error(f"Помилка під час виконання експериментів: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
