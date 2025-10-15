"""
AIOps Quality Project - FastAPI Inference Service
"""

import os
import pickle
import logging
import asyncio
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import numpy as np
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response
import requests
import json
from sklearn.metrics import mean_squared_error
import pandas as pd
from drift_detector import ProfessionalDriftDetector, create_professional_drift_detector, ALIBI_AVAILABLE, GE_AVAILABLE

# Налаштування логування
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Prometheus метрики
REQUEST_COUNT = Counter('inference_requests_total', 'Total number of inference requests', ['model_version', 'status'])
REQUEST_DURATION = Histogram('inference_request_duration_seconds', 'Duration of inference requests')
PREDICTION_SCORE = Histogram('prediction_score', 'Prediction scores distribution')
DRIFT_SCORE = Histogram('data_drift_score', 'Data drift scores distribution')
DRIFT_DETECTED = Counter('data_drift_detected_total', 'Total number of drift detections', ['is_drift'])

app = FastAPI(
    title="AIOps Quality Inference API",
    description="API для інференсу моделі якості коду",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Модель для запиту
class CodeQualityRequest(BaseModel):
    lines_of_code: int = Field(..., ge=1, le=100000, description="Кількість рядків коду")
    complexity: float = Field(..., ge=0.0, le=100.0, description="Цикломатична складність")
    test_coverage: float = Field(..., ge=0.0, le=100.0, description="Покриття тестами (%)")
    code_duplication: float = Field(..., ge=0.0, le=100.0, description="Дублювання коду (%)")
    maintainability_index: float = Field(..., ge=0.0, le=100.0, description="Індекс підтримуваності")
    technical_debt: float = Field(..., ge=0.0, le=1000.0, description="Технічний борг (години)")
    security_vulnerabilities: int = Field(..., ge=0, le=100, description="Кількість вразливостей безпеки")
    performance_issues: int = Field(..., ge=0, le=50, description="Кількість проблем продуктивності")
    documentation_coverage: float = Field(..., ge=0.0, le=100.0, description="Покриття документацією (%)")
    code_review_score: float = Field(..., ge=0.0, le=10.0, description="Оцінка code review")

class PredictionResponse(BaseModel):
    prediction: float = Field(..., description="Прогнозована якість коду (0-100)")
    confidence: float = Field(..., description="Рівень впевненості (0-1)")
    quality_level: str = Field(..., description="Рівень якості: excellent/good/fair/poor")
    recommendations: List[str] = Field(..., description="Рекомендації для покращення")
    model_version: str = Field(..., description="Версія моделі")
    timestamp: str = Field(..., description="Час прогнозу")

class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_version: Optional[str] = None
    uptime: str

# Глобальні змінні
model = None
model_version = None
model_loaded_at = None
reference_data = None  # Референсні дані для детекції дрейфу
drift_threshold = float(os.getenv("DRIFT_THRESHOLD", "0.05"))  # Поріг дрейфу
drift_detector = None  # Професійний детектор дрейфу
webhook_url = os.getenv("DRIFT_WEBHOOK_URL", None)  # URL для webhook

class DriftDetector:
    """Детектор дрейфу даних"""
    
    def __init__(self, reference_data: np.ndarray, threshold: float = 0.1):
        self.reference_data = reference_data
        self.threshold = threshold
        self.reference_mean = np.mean(reference_data, axis=0)
        self.reference_std = np.std(reference_data, axis=0)
    
    def detect_drift(self, new_data: np.ndarray) -> Tuple[bool, float]:
        """
        Детекція дрейфу даних
        
        Args:
            new_data: Нові дані для перевірки
            
        Returns:
            Tuple[bool, float]: (is_drift, drift_score)
        """
        try:
            # Обчислення статистик нових даних
            new_mean = np.mean(new_data, axis=0)
            
            # Обчислення відстані між розподілами (простий підхід)
            mean_diff = np.abs(new_mean - self.reference_mean)
            normalized_diff = mean_diff / (self.reference_std + 1e-8)  # Додаємо мале число для уникнення ділення на 0
            
            # Середня нормалізована відстань як метрика дрейфу
            drift_score = np.mean(normalized_diff)
            
            is_drift = drift_score > self.threshold
            
            logger.info(f"🔍 Drift detection: score={drift_score:.4f}, threshold={self.threshold}, is_drift={is_drift}")
            
            return is_drift, drift_score
            
        except Exception as e:
            logger.error(f"❌ Error in drift detection: {e}")
            return False, 0.0

def load_model():
    """Завантаження моделі при старті"""
    global model, model_version, model_loaded_at, reference_data, drift_detector
    
    model_path = os.getenv("MODEL_PATH", "/app/model/best_model.pkl")
    
    try:
        if os.path.exists(model_path):
            with open(model_path, 'rb') as f:
                model = pickle.load(f)
            model_version = os.getenv("MODEL_VERSION", "1.0.0")
            model_loaded_at = datetime.now()
            logger.info(f"✅ Модель завантажена: {model_path}, версія: {model_version}")
        else:
            logger.warning(f"⚠️ Файл моделі не знайдено: {model_path}")
            # Створюємо dummy модель для демонстрації
            model = create_dummy_model()
            model_version = "dummy-1.0.0"
            model_loaded_at = datetime.now()
            logger.info("✅ Dummy модель створена для демонстрації")
        
        # Завантаження референсних даних для детекції дрейфу
        load_reference_data()
        
        # Ініціалізація професійного детектора дрейфу
        initialize_drift_detector()
        
    except Exception as e:
        logger.error(f"❌ Помилка завантаження моделі: {e}")
        model = create_dummy_model()
        model_version = "dummy-1.0.0"
        model_loaded_at = datetime.now()

def load_reference_data():
    """Завантаження референсних даних для детекції дрейфу"""
    global reference_data
    
    try:
        reference_data_path = os.getenv("REFERENCE_DATA_PATH", "/app/data/reference_data.csv")
        
        if os.path.exists(reference_data_path):
            df = pd.read_csv(reference_data_path)
            # Вибираємо тільки числові колонки (ознаки)
            numeric_columns = df.select_dtypes(include=[np.number]).columns
            reference_data = df[numeric_columns].values
            logger.info(f"✅ Референсні дані завантажені: {reference_data.shape}")
        else:
            # Генеруємо синтетичні референсні дані
            logger.warning(f"⚠️ Референсні дані не знайдено: {reference_data_path}")
            reference_data = generate_synthetic_reference_data()
            logger.info(f"✅ Синтетичні референсні дані згенеровані: {reference_data.shape}")
            
    except Exception as e:
        logger.error(f"❌ Помилка завантаження референсних даних: {e}")
        reference_data = generate_synthetic_reference_data()

def generate_synthetic_reference_data(n_samples: int = 1000) -> np.ndarray:
    """Генерація синтетичних референсних даних"""
    np.random.seed(42)
    
    # Генерація даних з нормальним розподілом
    data = np.random.normal(0, 1, (n_samples, 10))  # 10 ознак
    
    # Додаємо деяку структуру до даних
    data[:, 0] = np.random.uniform(100, 10000, n_samples)  # lines_of_code
    data[:, 1] = np.random.uniform(1, 50, n_samples)       # complexity
    data[:, 2] = np.random.uniform(0, 100, n_samples)     # test_coverage
    data[:, 3] = np.random.uniform(0, 30, n_samples)      # code_duplication
    data[:, 4] = np.random.uniform(0, 100, n_samples)     # maintainability_index
    data[:, 5] = np.random.uniform(0, 200, n_samples)    # technical_debt
    data[:, 6] = np.random.randint(0, 10, n_samples)      # security_vulnerabilities
    data[:, 7] = np.random.randint(0, 20, n_samples)      # performance_issues
    data[:, 8] = np.random.uniform(0, 100, n_samples)     # documentation_coverage
    data[:, 9] = np.random.uniform(0, 10, n_samples)      # code_review_score
    
    return data

def initialize_drift_detector():
    """Ініціалізація професійного детектора дрейфу"""
    global drift_detector, reference_data, drift_threshold, webhook_url
    
    if reference_data is None:
        logger.warning("⚠️ Референсні дані не завантажені, пропускаємо ініціалізацію детектора")
        return
    
    try:
        # Створюємо професійний детектор
        detector_type = os.getenv("DRIFT_DETECTOR_TYPE", "ks")  # ks, mmd, chi2
        
        drift_detector = create_professional_drift_detector(
            reference_data=reference_data,
            detector_type=detector_type,
            drift_threshold=drift_threshold,
            webhook_url=webhook_url
        )
        
        logger.info(f"✅ Професійний детектор дрейфу ініціалізовано: {detector_type}")
        
    except Exception as e:
        logger.error(f"❌ Помилка ініціалізації професійного детектора: {e}")
        drift_detector = None

def make_prediction(data: np.ndarray) -> Tuple[np.ndarray, Dict]:
    """
    Основна функція прогнозування
    
    Args:
        data: Вхідні дані для прогнозування
        
    Returns:
        Tuple[np.ndarray, Dict]: (predictions, metadata)
    """
    if not model:
        raise ValueError("Модель не завантажена")
    
    try:
        # Прогнозування
        predictions = model.predict(data)
        
        # Перевірка що predictions це масив
        if not isinstance(predictions, np.ndarray):
            predictions = np.array(predictions)
        
        # Метадані про прогнозування (тільки серіалізовані типи)
        metadata = {
            "model_version": str(model_version) if model_version is not None else None,
            "timestamp": datetime.now().isoformat(),
            "input_shape": [int(x) for x in list(data.shape)],
            "predictions_count": int(len(predictions))
        }
        
        logger.info(f"📊 Прогнозування завершено: {len(predictions)} прогнозів")
        
        return predictions, metadata
        
    except Exception as e:
        logger.error(f"❌ Помилка прогнозування: {e}")
        raise ValueError(f"Помилка прогнозування: {str(e)}")

async def detect_data_drift_async(new_data: np.ndarray) -> Optional[Dict[str, Any]]:
    """
    Асинхронна детекція дрейфу даних з використанням професійних інструментів
    
    Args:
        new_data: Нові дані для перевірки
        
    Returns:
        Optional[Dict]: Результати детекції дрейфу або None
    """
    global drift_detector
    
    if drift_detector is None:
        logger.warning("⚠️ Професійний детектор дрейфу не ініціалізований")
        return None
    
    try:
        # Виконуємо детекцію дрейфу в окремому потоці
        loop = asyncio.get_event_loop()
        
        # Асинхронне виконання професійної детекції дрейфу
        drift_results = await loop.run_in_executor(
            None, drift_detector.detect_drift, new_data
        )
        
        return drift_results
        
    except Exception as e:
        logger.error(f"❌ Помилка асинхронної детекції дрейфу: {e}")
        return None

def create_dummy_model():
    """Створення dummy моделі для демонстрації"""
    class DummyModel:
        def predict(self, X):
            # Простий алгоритм на основі вхідних параметрів
            scores = []
            for row in X:
                # Нормалізація та вагові коефіцієнти
                loc_score = min(row[0] / 1000, 1.0) * 0.1
                complexity_score = max(0, 1.0 - row[1] / 50) * 0.2
                test_score = row[2] / 100 * 0.25
                duplication_score = max(0, 1.0 - row[3] / 20) * 0.15
                maintainability_score = row[4] / 100 * 0.2
                debt_score = max(0, 1.0 - row[5] / 100) * 0.1
                
                total_score = (loc_score + complexity_score + test_score + 
                             duplication_score + maintainability_score + debt_score) * 100
                scores.append(max(0, min(100, total_score)))
            
            return np.array(scores)
    
    return DummyModel()

def get_quality_level(score: float) -> str:
    """Визначення рівня якості"""
    if score >= 80:
        return "excellent"
    elif score >= 60:
        return "good"
    elif score >= 40:
        return "fair"
    else:
        return "poor"

def get_recommendations(score: float, request: CodeQualityRequest) -> List[str]:
    """Генерація рекомендацій"""
    recommendations = []
    
    if request.test_coverage < 70:
        recommendations.append("Покращити покриття тестами до мінімум 70%")
    
    if request.code_duplication > 10:
        recommendations.append("Зменшити дублювання коду")
    
    if request.complexity > 20:
        recommendations.append("Спростити складність коду")
    
    if request.technical_debt > 50:
        recommendations.append("Планувати рефакторинг для зменшення технічного боргу")
    
    if request.security_vulnerabilities > 0:
        recommendations.append("Виправити вразливості безпеки")
    
    if request.documentation_coverage < 50:
        recommendations.append("Покращити документацію коду")
    
    if not recommendations:
        recommendations.append("Код має хорошу якість, продовжуйте підтримувати стандарти")
    
    return recommendations

@app.on_event("startup")
async def startup_event():
    """Ініціалізація при запуску"""
    logger.info("🚀 Запуск AIOps Quality Inference API")
    load_model()

@app.get("/", response_model=Dict[str, str])
async def root():
    """Кореневий ендпоінт"""
    return {
        "message": "AIOps Quality Inference API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Перевірка здоров'я сервісу"""
    uptime = "unknown"
    if model_loaded_at:
        uptime = str(datetime.now() - model_loaded_at)
    
    return HealthResponse(
        status="healthy" if model else "unhealthy",
        model_loaded=model is not None,
        model_version=model_version,
        uptime=uptime
    )

@app.post("/predict", response_model=PredictionResponse)
async def predict_quality(request: CodeQualityRequest, background_tasks: BackgroundTasks):
    """Прогнозування якості коду з детекцією дрейфу"""
    if not model:
        raise HTTPException(status_code=503, detail="Модель не завантажена")
    
    try:
        # Підготовка даних
        X = np.array([[
            request.lines_of_code,
            request.complexity,
            request.test_coverage,
            request.code_duplication,
            request.maintainability_index,
            request.technical_debt,
            request.security_vulnerabilities,
            request.performance_issues,
            request.documentation_coverage,
            request.code_review_score
        ]])
        
        # Використання основної функції прогнозування
        predictions, metadata = make_prediction(X)
        prediction = predictions[0]
        
        # Обчислення додаткових метрик
        confidence = min(0.95, max(0.5, prediction / 100))
        quality_level = get_quality_level(prediction)
        recommendations = get_recommendations(prediction, request)
        
        # Асинхронна детекція дрейфу (опціонально)
        drift_result = None
        try:
            drift_result = await detect_data_drift_async(X)
        except Exception as e:
            logger.warning(f"⚠️ Помилка детекції дрейфу: {e}")
        
        # Логування метрик
        background_tasks.add_task(log_metrics, prediction, quality_level, drift_result)
        
        logger.info(f"📊 Прогноз: {prediction:.2f}, Рівень: {quality_level}")
        if drift_result:
            is_drift = drift_result.get("drift_detected", False)
            drift_score = drift_result.get("drift_score", 0.0)
            logger.info(f"🔍 Drift detection: is_drift={is_drift}, score={drift_score:.4f}")
        
        return PredictionResponse(
            prediction=round(prediction, 2),
            confidence=round(confidence, 3),
            quality_level=quality_level,
            recommendations=recommendations,
            model_version=model_version,
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"❌ Помилка прогнозування: {e}")
        raise HTTPException(status_code=500, detail=f"Помилка прогнозування: {str(e)}")

def log_metrics(prediction: float, quality_level: str, drift_result: Optional[Dict[str, Any]] = None):
    """Логування метрик в Prometheus"""
    REQUEST_COUNT.labels(model_version=model_version, status="success").inc()
    PREDICTION_SCORE.observe(prediction)
    
    # Логування метрик дрейфу якщо доступні
    if drift_result:
        drift_score = drift_result.get("drift_score", 0.0)
        is_drift = drift_result.get("drift_detected", False)
        
        DRIFT_SCORE.observe(drift_score)
        DRIFT_DETECTED.labels(is_drift=str(is_drift)).inc()
        
        logger.info(f"📊 Drift metrics: is_drift={is_drift}, score={drift_score:.4f}")
        
        # Додаткове логування для детекції дрейфу
        if is_drift:
            logger.warning(f"🚨 DRIFT DETECTED! Score: {drift_score:.4f}")
            if drift_result.get("webhook_sent"):
                logger.info("✅ Webhook повідомлення відправлено")

@app.post("/predict-batch")
async def predict_batch(data: List[List[float]], background_tasks: BackgroundTasks):
    """Batch прогнозування з детекцією дрейфу"""
    if not model:
        raise HTTPException(status_code=503, detail="Модель не завантажена")
    
    try:
        # Конвертація в numpy array
        X = np.array(data)
        
        if X.shape[1] != 10:
            raise HTTPException(status_code=400, detail="Очікується 10 ознак на зразок")
        
        # Використання основної функції прогнозування
        predictions, metadata = make_prediction(X)
        
        # Асинхронна детекція дрейфу для batch даних
        drift_result = None
        try:
            drift_result = await detect_data_drift_async(X)
        except Exception as e:
            logger.warning(f"⚠️ Помилка детекції дрейфу: {e}")
        
        # Логування метрик
        for prediction in predictions:
            quality_level = get_quality_level(prediction)
            background_tasks.add_task(log_metrics, prediction, quality_level, drift_result)
        
        logger.info(f"📊 Batch прогнозування: {len(predictions)} прогнозів")
        if drift_result:
            is_drift = drift_result.get("drift_detected", False)
            drift_score = drift_result.get("drift_score", 0.0)
            logger.info(f"🔍 Batch drift detection: is_drift={is_drift}, score={drift_score:.4f}")
        
        return {
            "predictions": predictions.tolist(),
            "metadata": metadata,
            "drift_detection": {
                "is_drift": (bool(drift_result.get("drift_detected"))
                              if drift_result is not None and drift_result.get("drift_detected") is not None else None),
                "drift_score": (float(drift_result.get("drift_score"))
                                 if drift_result is not None and drift_result.get("drift_score") is not None else None),
                "p_value": (float(drift_result.get("p_value"))
                            if drift_result is not None and drift_result.get("p_value") is not None else None),
                "detector_type": (str(drift_result.get("detector_type"))
                                   if drift_result is not None and drift_result.get("detector_type") is not None else None),
                "webhook_sent": (bool(drift_result.get("webhook_sent"))
                                  if drift_result is not None and drift_result.get("webhook_sent") is not None else None)
            }
        }
        
    except Exception as e:
        logger.error(f"❌ Помилка batch прогнозування: {e}")
        raise HTTPException(status_code=500, detail=f"Помилка batch прогнозування: {str(e)}")

@app.get("/drift-status")
async def get_drift_status():
    """Отримання статусу детекції дрейфу"""
    global drift_detector, reference_data, drift_threshold
    
    if reference_data is None:
        return {
            "status": "not_initialized",
            "message": "Референсні дані не завантажені",
            "reference_data_shape": None,
            "drift_threshold": drift_threshold,
            "detector_type": None,
            "webhook_url": webhook_url
        }
    
    if drift_detector is None:
        return {
            "status": "detector_not_ready",
            "message": "Професійний детектор дрейфу не ініціалізований",
            "reference_data_shape": reference_data.shape,
            "drift_threshold": drift_threshold,
            "detector_type": None,
            "webhook_url": webhook_url
        }
    
    return {
        "status": "ready",
        "message": "Професійний детектор дрейфу готовий до роботи",
        "reference_data_shape": reference_data.shape,
        "drift_threshold": drift_threshold,
        "detector_type": drift_detector.detector_type,
        "webhook_url": webhook_url,
        "alibi_available": ALIBI_AVAILABLE,
        "ge_available": GE_AVAILABLE
    }

@app.get("/metrics")
async def metrics():
    """Prometheus метрики"""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.post("/retrain")
async def trigger_retrain(background_tasks: BackgroundTasks):
    """Запуск retrain моделі"""
    logger.info("🔄 Запуск retrain моделі")
    
    # Відправка запиту на retrain сервіс
    retrain_url = os.getenv("RETRAIN_SERVICE_URL", "http://retrain-service:8001/retrain")
    
    try:
        response = requests.post(retrain_url, timeout=30)
        if response.status_code == 200:
            logger.info("✅ Retrain запущено успішно")
            return {"status": "success", "message": "Retrain запущено"}
        else:
            logger.error(f"❌ Помилка retrain: {response.status_code}")
            return {"status": "error", "message": f"Помилка retrain: {response.status_code}"}
    except Exception as e:
        logger.error(f"❌ Помилка запуску retrain: {e}")
        return {"status": "error", "message": f"Помилка запуску retrain: {str(e)}"}

@app.get("/model/info")
async def model_info():
    """Інформація про модель"""
    return {
        "version": model_version,
        "loaded_at": model_loaded_at.isoformat() if model_loaded_at else None,
        "status": "loaded" if model else "not_loaded",
        "features": [
            "lines_of_code", "complexity", "test_coverage", "code_duplication",
            "maintainability_index", "technical_debt", "security_vulnerabilities",
            "performance_issues", "documentation_coverage", "code_review_score"
        ]
    }

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=True,
        log_level="info"
    )
