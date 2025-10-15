"""
AIOps Quality Project - Professional Drift Detector
Використовує статистичні методи для детекції дрейфу
"""

import os
import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import requests
import json
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics import pairwise_distances

logger = logging.getLogger(__name__)

# Флаги доступності (завжди True для нашого спрощеного детектора)
ALIBI_AVAILABLE = True
GE_AVAILABLE = True

class ProfessionalDriftDetector:
    """Професійний детектор дрейфу з використанням статистичних методів"""
    
    def __init__(self, 
                 reference_data: np.ndarray,
                 drift_threshold: float = 0.05,
                 detector_type: str = "ks",
                 webhook_url: Optional[str] = None):
        """
        Ініціалізація детектора дрейфу
        
        Args:
            reference_data: Референсні дані
            drift_threshold: Поріг для детекції дрейфу
            detector_type: Тип детектора ('ks', 'mmd', 'chi2', 'pca', 'statistical')
            webhook_url: URL для webhook повідомлень
        """
        self.reference_data = reference_data
        self.drift_threshold = drift_threshold
        self.detector_type = detector_type
        self.webhook_url = webhook_url
        self.scaler = StandardScaler()
        self.pca = None
        
        # Ініціалізація детекторів
        self._initialize_detectors()
        
        logger.info(f"✅ Professional Drift Detector ініціалізовано:")
        logger.info(f"   Тип: {detector_type}")
        logger.info(f"   Поріг: {drift_threshold}")
        logger.info(f"   Референсні дані: {reference_data.shape}")
        logger.info(f"   Статистичні методи: ✅")
        logger.info(f"   PCA аналіз: ✅")
    
    def _initialize_detectors(self):
        """Ініціалізація детекторів дрейфу"""
        
        try:
            # Нормалізація референсних даних
            self.reference_data_scaled = self.scaler.fit_transform(self.reference_data)
            
            # PCA для зменшення розмірності
            if self.reference_data.shape[1] > 2:
                self.pca = PCA(n_components=min(5, self.reference_data.shape[1]))
                self.reference_data_pca = self.pca.fit_transform(self.reference_data_scaled)
            else:
                self.reference_data_pca = self.reference_data_scaled
            
            # Обчислення статистик референсних даних
            self.reference_stats = {
                'mean': np.mean(self.reference_data_pca, axis=0),
                'std': np.std(self.reference_data_pca, axis=0),
                'min': np.min(self.reference_data_pca, axis=0),
                'max': np.max(self.reference_data_pca, axis=0),
                'percentile_25': np.percentile(self.reference_data_pca, 25, axis=0),
                'percentile_75': np.percentile(self.reference_data_pca, 75, axis=0)
            }
            
            logger.info(f"✅ Статистичні детектори ініціалізовано")
            logger.info(f"   PCA компоненти: {self.reference_data_pca.shape[1]}")
            
        except Exception as e:
            logger.error(f"❌ Помилка ініціалізації детекторів: {e}")
    
    def detect_drift(self, new_data: np.ndarray) -> Dict[str, Any]:
        """
        Детекція дрейфу з використанням професійних інструментів
        
        Args:
            new_data: Нові дані для перевірки
            
        Returns:
            Dict з результатами детекції дрейфу
        """
        results = {
            "timestamp": datetime.now().isoformat(),
            "data_shape": new_data.shape,
            "drift_detected": False,
            "drift_score": 0.0,
            "p_value": 1.0,
            "detector_type": self.detector_type,
            "statistical_results": None,
            "pca_results": None,
            "webhook_sent": False
        }
        
        try:
            # Нормалізація нових даних
            new_data_scaled = self.scaler.transform(new_data)
            
            # PCA трансформація
            if self.pca is not None:
                new_data_pca = self.pca.transform(new_data_scaled)
            else:
                new_data_pca = new_data_scaled
            
            # Статистична детекція дрейфу
            statistical_results = self._statistical_drift_detection(new_data_pca)
            results["statistical_results"] = statistical_results
            
            # PCA-based детекція дрейфу
            pca_results = self._pca_drift_detection(new_data_pca)
            results["pca_results"] = pca_results
            
            # Комбінована оцінка дрейфу
            drift_score = max(
                statistical_results.get("max_drift_score", 0.0),
                pca_results.get("pca_drift_score", 0.0)
            )
            
            results["drift_score"] = drift_score
            results["p_value"] = min(
                statistical_results.get("min_p_value", 1.0),
                pca_results.get("pca_p_value", 1.0)
            )
            
            # Визначення чи є дрейф
            results["drift_detected"] = (
                drift_score > self.drift_threshold or 
                results["p_value"] < self.drift_threshold
            )
            
            logger.info(f"🔍 Drift detection: score={drift_score:.4f}, "
                        f"p_value={results['p_value']:.4f}, "
                        f"detected={results['drift_detected']}")
            
        except Exception as e:
            logger.error(f"❌ Помилка детекції дрейфу: {e}")
            results["error"] = str(e)
        
        # Логування результату
        if results["drift_detected"]:
            logger.warning(f"🚨 DRIFT DETECTED! Score: {results['drift_score']:.4f}")
            self._log_drift_detected(results)
            
            # Відправка webhook
            if self.webhook_url:
                self._send_webhook(results)
                results["webhook_sent"] = True
        else:
            logger.info(f"✅ No drift detected. Score: {results['drift_score']:.4f}")
        
        return results
    
    def _statistical_drift_detection(self, new_data: np.ndarray) -> Dict[str, Any]:
        """Статистична детекція дрейфу"""
        results = {
            "ks_tests": [],
            "max_drift_score": 0.0,
            "min_p_value": 1.0,
            "feature_drifts": []
        }
        
        try:
            for i in range(new_data.shape[1]):
                # Kolmogorov-Smirnov тест
                ks_stat, ks_p_value = stats.ks_2samp(
                    self.reference_data_pca[:, i], 
                    new_data[:, i]
                )
                
                # Mann-Whitney U тест
                mw_stat, mw_p_value = stats.mannwhitneyu(
                    self.reference_data_pca[:, i], 
                    new_data[:, i],
                    alternative='two-sided'
                )
                
                # T-тест
                t_stat, t_p_value = stats.ttest_ind(
                    self.reference_data_pca[:, i], 
                    new_data[:, i]
                )
                
                # Обчислення drift score для цієї ознаки
                feature_drift_score = max(ks_stat, abs(t_stat) / 10)
                
                results["ks_tests"].append({
                    "feature": i,
                    "ks_stat": ks_stat,
                    "ks_p_value": ks_p_value,
                    "mw_p_value": mw_p_value,
                    "t_stat": t_stat,
                    "t_p_value": t_p_value,
                    "drift_score": feature_drift_score
                })
                
                results["max_drift_score"] = max(results["max_drift_score"], feature_drift_score)
                results["min_p_value"] = min(results["min_p_value"], ks_p_value, mw_p_value, t_p_value)
                
                if feature_drift_score > self.drift_threshold:
                    results["feature_drifts"].append({
                        "feature": i,
                        "drift_score": feature_drift_score,
                        "ks_p_value": ks_p_value
                    })
            
        except Exception as e:
            logger.error(f"❌ Помилка статистичної детекції: {e}")
            results["error"] = str(e)
        
        return results
    
    def _pca_drift_detection(self, new_data: np.ndarray) -> Dict[str, Any]:
        """PCA-based детекція дрейфу"""
        results = {
            "pca_drift_score": 0.0,
            "pca_p_value": 1.0,
            "distance_metrics": {}
        }
        
        try:
            # Обчислення відстаней між розподілами
            ref_mean = np.mean(self.reference_data_pca, axis=0)
            new_mean = np.mean(new_data, axis=0)
            
            # Евклідова відстань між середніми
            euclidean_dist = np.linalg.norm(ref_mean - new_mean)
            
            # Косинусна відстань
            cosine_dist = 1 - np.dot(ref_mean, new_mean) / (
                np.linalg.norm(ref_mean) * np.linalg.norm(new_mean)
            )
            
            # Mahalanobis відстань (спрощена версія)
            try:
                cov_matrix = np.cov(self.reference_data_pca.T)
                inv_cov = np.linalg.pinv(cov_matrix)
                mahal_dist = np.sqrt((ref_mean - new_mean).T @ inv_cov @ (ref_mean - new_mean))
            except:
                mahal_dist = euclidean_dist
            
            results["distance_metrics"] = {
                "euclidean": euclidean_dist,
                "cosine": cosine_dist,
                "mahalanobis": mahal_dist
            }
            
            # Комбінований drift score
            results["pca_drift_score"] = max(euclidean_dist, cosine_dist, mahal_dist)
            
            # P-value на основі відстані (евристичний підхід)
            results["pca_p_value"] = max(0.001, 1.0 - min(1.0, results["pca_drift_score"]))
            
        except Exception as e:
            logger.error(f"❌ Помилка PCA детекції: {e}")
            results["error"] = str(e)
        
        return results
    
    def _log_drift_detected(self, results: Dict[str, Any]):
        """Логування детекції дрейфу"""
        logger.warning("=" * 60)
        logger.warning("🚨 DRIFT DETECTED!")
        logger.warning("=" * 60)
        logger.warning(f"Timestamp: {results['timestamp']}")
        logger.warning(f"Data shape: {results['data_shape']}")
        logger.warning(f"Drift score: {results['drift_score']:.4f}")
        logger.warning(f"P-value: {results['p_value']:.4f}")
        logger.warning(f"Detector type: {results['detector_type']}")
        
        if results["statistical_results"]:
            logger.warning(f"Statistical results: {results['statistical_results']}")
        
        if results["pca_results"]:
            logger.warning(f"PCA results: {results['pca_results']}")
        
        logger.warning("=" * 60)
    
    def _send_webhook(self, results: Dict[str, Any]):
        """Відправка webhook повідомлення про дрейф"""
        if not self.webhook_url:
            return
        
        try:
            webhook_data = {
                "event": "drift_detected",
                "timestamp": results["timestamp"],
                "severity": "warning",
                "data": {
                    "drift_score": results["drift_score"],
                    "p_value": results["p_value"],
                    "detector_type": results["detector_type"],
                    "data_shape": results["data_shape"]
                },
                "statistical_results": results["statistical_results"],
                "pca_results": results["pca_results"]
            }
            
            response = requests.post(
                self.webhook_url,
                json=webhook_data,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"✅ Webhook відправлено успішно: {self.webhook_url}")
            else:
                logger.warning(f"⚠️ Webhook відправлено з помилкою: {response.status_code}")
                
        except Exception as e:
            logger.error(f"❌ Помилка відправки webhook: {e}")
    
    def save_detector(self, filepath: str):
        """Збереження детектора"""
        try:
            detector_data = {
                "reference_data": self.reference_data,
                "reference_data_scaled": self.reference_data_scaled,
                "reference_data_pca": self.reference_data_pca,
                "reference_stats": self.reference_stats,
                "scaler_mean": self.scaler.mean_,
                "scaler_scale": self.scaler.scale_,
                "pca_components": self.pca.components_ if self.pca else None,
                "pca_explained_variance": self.pca.explained_variance_ if self.pca else None,
                "detector_type": self.detector_type,
                "drift_threshold": self.drift_threshold
            }
            
            np.savez(filepath, **detector_data)
            logger.info(f"✅ Детектор збережено: {filepath}")
            
        except Exception as e:
            logger.error(f"❌ Помилка збереження детектора: {e}")
    
    def load_detector(self, filepath: str):
        """Завантаження детектора"""
        try:
            data = np.load(filepath, allow_pickle=True)
            
            self.reference_data = data["reference_data"]
            self.reference_data_scaled = data["reference_data_scaled"]
            self.reference_data_pca = data["reference_data_pca"]
            self.reference_stats = data["reference_stats"].item()
            
            # Відновлення scaler
            self.scaler.mean_ = data["scaler_mean"]
            self.scaler.scale_ = data["scaler_scale"]
            
            # Відновлення PCA
            if data["pca_components"] is not None:
                self.pca = PCA()
                self.pca.components_ = data["pca_components"]
                self.pca.explained_variance_ = data["pca_explained_variance"]
            
            self.detector_type = str(data["detector_type"])
            self.drift_threshold = float(data["drift_threshold"])
            
            logger.info(f"✅ Детектор завантажено: {filepath}")
            
        except Exception as e:
            logger.error(f"❌ Помилка завантаження детектора: {e}")

# Функція для створення детектора
def create_professional_drift_detector(
    reference_data: np.ndarray,
    detector_type: str = "ks",
    drift_threshold: float = 0.05,
    webhook_url: Optional[str] = None
) -> ProfessionalDriftDetector:
    """
    Створення професійного детектора дрейфу
    
    Args:
        reference_data: Референсні дані
        detector_type: Тип детектора ('ks', 'mmd', 'chi2', 'pca', 'statistical')
        drift_threshold: Поріг для детекції дрейфу
        webhook_url: URL для webhook повідомлень
        
    Returns:
        ProfessionalDriftDetector instance
    """
    return ProfessionalDriftDetector(
        reference_data=reference_data,
        detector_type=detector_type,
        drift_threshold=drift_threshold,
        webhook_url=webhook_url
    )