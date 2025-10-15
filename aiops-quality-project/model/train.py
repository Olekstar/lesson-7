"""
AIOps Quality Project - Model Training Script
"""

import os
import pickle
import logging
import json
import numpy as np
import pandas as pd
from datetime import datetime
from typing import Dict, List, Tuple
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from sklearn.preprocessing import StandardScaler
import joblib
import requests
from fastapi import FastAPI, BackgroundTasks
import uvicorn

# Налаштування логування
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AIOps Model Retrain Service")

class TrainingConfig:
    """Конфігурація тренування"""
    def __init__(self):
        self.model_path = os.getenv("MODEL_PATH", "/app/model/best_model.pkl")
        self.data_path = os.getenv("DATA_PATH", "/app/data/training_data.csv")
        self.test_size = float(os.getenv("TEST_SIZE", "0.2"))
        self.random_state = int(os.getenv("RANDOM_STATE", "42"))
        self.n_estimators = int(os.getenv("N_ESTIMATORS", "100"))
        self.max_depth = int(os.getenv("MAX_DEPTH", "10"))
        self.min_samples_split = int(os.getenv("MIN_SAMPLES_SPLIT", "5"))
        self.min_samples_leaf = int(os.getenv("MIN_SAMPLES_LEAF", "2"))

def generate_synthetic_data(n_samples: int = 1000) -> pd.DataFrame:
    """Генерація синтетичних даних для тренування"""
    logger.info(f"🔄 Генерація {n_samples} синтетичних зразків...")
    
    np.random.seed(42)
    
    # Генерація ознак
    data = {
        'lines_of_code': np.random.randint(100, 10000, n_samples),
        'complexity': np.random.uniform(1, 50, n_samples),
        'test_coverage': np.random.uniform(0, 100, n_samples),
        'code_duplication': np.random.uniform(0, 30, n_samples),
        'maintainability_index': np.random.uniform(0, 100, n_samples),
        'technical_debt': np.random.uniform(0, 200, n_samples),
        'security_vulnerabilities': np.random.randint(0, 10, n_samples),
        'performance_issues': np.random.randint(0, 20, n_samples),
        'documentation_coverage': np.random.uniform(0, 100, n_samples),
        'code_review_score': np.random.uniform(0, 10, n_samples)
    }
    
    df = pd.DataFrame(data)
    
    # Генерація цільової змінної (якість коду) на основі ознак
    quality_scores = []
    for _, row in df.iterrows():
        # Простий алгоритм для генерації якості коду
        score = 0
        
        # Позитивні фактори
        score += min(row['test_coverage'] / 10, 10)  # Тести
        score += min(row['maintainability_index'] / 10, 10)  # Підтримуваність
        score += min(row['documentation_coverage'] / 10, 10)  # Документація
        score += min(row['code_review_score'], 10)  # Code review
        
        # Негативні фактори
        score -= min(row['complexity'] / 5, 10)  # Складність
        score -= min(row['code_duplication'] / 3, 10)  # Дублювання
        score -= min(row['technical_debt'] / 20, 10)  # Технічний борг
        score -= min(row['security_vulnerabilities'] * 2, 10)  # Вразливості
        score -= min(row['performance_issues'] * 0.5, 5)  # Проблеми продуктивності
        
        # Нормалізація до 0-100
        score = max(0, min(100, score + 50))  # Базовий рівень 50
        quality_scores.append(score)
    
    df['quality_score'] = quality_scores
    
    logger.info(f"✅ Згенеровано {len(df)} зразків з якістю коду")
    logger.info(f"📊 Статистика якості: min={df['quality_score'].min():.2f}, "
                f"max={df['quality_score'].max():.2f}, "
                f"mean={df['quality_score'].mean():.2f}")
    
    return df

def prepare_data(df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    """Підготовка даних для тренування"""
    logger.info("🔄 Підготовка даних...")
    
    # Ознаки
    feature_columns = [
        'lines_of_code', 'complexity', 'test_coverage', 'code_duplication',
        'maintainability_index', 'technical_debt', 'security_vulnerabilities',
        'performance_issues', 'documentation_coverage', 'code_review_score'
    ]
    
    X = df[feature_columns].values
    y = df['quality_score'].values
    
    logger.info(f"📊 Розмір даних: {X.shape[0]} зразків, {X.shape[1]} ознак")
    
    return X, y

def train_model(X: np.ndarray, y: np.ndarray, config: TrainingConfig) -> Dict:
    """Тренування моделі"""
    logger.info("🔄 Початок тренування моделі...")
    
    # Розділення на тренувальний та тестовий набори
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=config.test_size, random_state=config.random_state
    )
    
    logger.info(f"📊 Тренувальний набір: {X_train.shape[0]} зразків")
    logger.info(f"📊 Тестовий набір: {X_test.shape[0]} зразків")
    
    # Створення та тренування моделі
    model = RandomForestRegressor(
        n_estimators=config.n_estimators,
        max_depth=config.max_depth,
        min_samples_split=config.min_samples_split,
        min_samples_leaf=config.min_samples_leaf,
        random_state=config.random_state,
        n_jobs=-1
    )
    
    # Тренування
    model.fit(X_train, y_train)
    
    # Прогнозування
    y_pred_train = model.predict(X_train)
    y_pred_test = model.predict(X_test)
    
    # Обчислення метрик
    train_mse = mean_squared_error(y_train, y_pred_train)
    test_mse = mean_squared_error(y_test, y_pred_test)
    train_r2 = r2_score(y_train, y_pred_train)
    test_r2 = r2_score(y_test, y_pred_test)
    train_mae = mean_absolute_error(y_train, y_pred_train)
    test_mae = mean_absolute_error(y_test, y_pred_test)
    
    # Cross-validation
    cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring='r2')
    
    # Важливість ознак
    feature_names = [
        'lines_of_code', 'complexity', 'test_coverage', 'code_duplication',
        'maintainability_index', 'technical_debt', 'security_vulnerabilities',
        'performance_issues', 'documentation_coverage', 'code_review_score'
    ]
    feature_importance = dict(zip(feature_names, model.feature_importances_))
    
    metrics = {
        'train_mse': train_mse,
        'test_mse': test_mse,
        'train_r2': train_r2,
        'test_r2': test_r2,
        'train_mae': train_mae,
        'test_mae': test_mae,
        'cv_mean': cv_scores.mean(),
        'cv_std': cv_scores.std(),
        'feature_importance': feature_importance
    }
    
    logger.info("✅ Модель натренована!")
    logger.info(f"📊 Метрики:")
    logger.info(f"   Train R²: {train_r2:.4f}")
    logger.info(f"   Test R²: {test_r2:.4f}")
    logger.info(f"   Train MAE: {train_mae:.4f}")
    logger.info(f"   Test MAE: {test_mae:.4f}")
    logger.info(f"   CV R²: {cv_scores.mean():.4f} ± {cv_scores.std():.4f}")
    
    return {
        'model': model,
        'metrics': metrics,
        'feature_names': feature_names
    }

def save_model(model_data: Dict, config: TrainingConfig) -> str:
    """Збереження моделі"""
    logger.info("💾 Збереження моделі...")
    
    # Створення директорії якщо не існує
    os.makedirs(os.path.dirname(config.model_path), exist_ok=True)
    
    # Збереження моделі
    with open(config.model_path, 'wb') as f:
        pickle.dump(model_data['model'], f)
    
    # Збереження метаданих
    metadata = {
        'version': f"1.{datetime.now().strftime('%Y%m%d%H%M%S')}",
        'trained_at': datetime.now().isoformat(),
        'metrics': model_data['metrics'],
        'feature_names': model_data['feature_names'],
        'model_type': 'RandomForestRegressor',
        'config': {
            'n_estimators': config.n_estimators,
            'max_depth': config.max_depth,
            'min_samples_split': config.min_samples_split,
            'min_samples_leaf': config.min_samples_leaf,
            'test_size': config.test_size,
            'random_state': config.random_state
        }
    }
    
    metadata_path = config.model_path.replace('.pkl', '_metadata.json')
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    
    logger.info(f"✅ Модель збережена: {config.model_path}")
    logger.info(f"✅ Метадані збережені: {metadata_path}")
    
    return metadata['version']

def send_metrics_to_prometheus(metrics: Dict, model_version: str):
    """Відправка метрик в Prometheus PushGateway"""
    try:
        pushgateway_url = os.getenv("PUSHGATEWAY_URL", "http://pushgateway:9091")
        
        metrics_data = f"""# TYPE model_training_r2_score gauge
model_training_r2_score{{version="{model_version}"}} {metrics['test_r2']}
# TYPE model_training_mae gauge
model_training_mae{{version="{model_version}"}} {metrics['test_mae']}
# TYPE model_training_mse gauge
model_training_mse{{version="{model_version}"}} {metrics['test_mse']}
"""
        
        response = requests.post(
            f"{pushgateway_url}/metrics/job/model_training",
            data=metrics_data,
            headers={'Content-Type': 'text/plain'},
            timeout=10
        )
        
        if response.status_code == 202:
            logger.info("✅ Метрики відправлено в Prometheus")
        else:
            logger.warning(f"⚠️ Помилка відправки метрик: {response.status_code}")
            
    except Exception as e:
        logger.warning(f"⚠️ Не вдалося відправити метрики: {e}")

def train_new_model():
    """Основний процес тренування"""
    logger.info("🚀 Початок процесу тренування нової моделі")
    
    # Конфігурація
    config = TrainingConfig()
    
    # Генерація або завантаження даних
    if os.path.exists(config.data_path):
        logger.info(f"📂 Завантаження даних з {config.data_path}")
        df = pd.read_csv(config.data_path)
    else:
        logger.info("🔄 Генерація синтетичних даних")
        df = generate_synthetic_data(1000)
        
        # Збереження даних
        os.makedirs(os.path.dirname(config.data_path), exist_ok=True)
        df.to_csv(config.data_path, index=False)
        logger.info(f"💾 Дані збережено в {config.data_path}")
    
    # Підготовка даних
    X, y = prepare_data(df)
    
    # Тренування моделі
    model_data = train_model(X, y, config)
    
    # Збереження моделі
    model_version = save_model(model_data, config)
    
    # Відправка метрик
    send_metrics_to_prometheus(model_data['metrics'], model_version)
    
    logger.info("🎉 Тренування завершено успішно!")
    
    return {
        'status': 'success',
        'model_version': model_version,
        'metrics': model_data['metrics']
    }

@app.get("/")
async def root():
    """Кореневий ендпоінт"""
    return {
        "message": "AIOps Model Retrain Service",
        "version": "1.0.0",
        "status": "running"
    }

@app.post("/retrain")
async def retrain_model(background_tasks: BackgroundTasks):
    """Запуск retrain моделі"""
    logger.info("🔄 Запуск retrain через API")
    
    try:
        result = train_new_model()
        return result
    except Exception as e:
        logger.error(f"❌ Помилка тренування: {e}")
        return {
            'status': 'error',
            'message': str(e)
        }

@app.get("/health")
async def health():
    """Перевірка здоров'я сервісу"""
    return {
        "status": "healthy",
        "service": "model-retrain",
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    # Запуск як окремий скрипт
    if len(os.sys.argv) > 1 and os.sys.argv[1] == "train":
        train_new_model()
    else:
        # Запуск як FastAPI сервіс
        port = int(os.getenv("PORT", 8001))
        uvicorn.run(
            "train:app",
            host="0.0.0.0",
            port=port,
            reload=True,
            log_level="info"
        )
