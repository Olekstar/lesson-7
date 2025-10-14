#!/usr/bin/env python3
"""
Простий скрипт для перегляду метрик з PushGateway
"""
import requests
import re
from datetime import datetime

def get_metrics():
    """Отримати метрики з PushGateway"""
    try:
        response = requests.get('http://localhost:9091/metrics')
        response.raise_for_status()
        return response.text
    except Exception as e:
        print(f"❌ Помилка підключення до PushGateway: {e}")
        return None

def parse_mlflow_metrics(metrics_text):
    """Парсити MLflow метрики з тексту"""
    mlflow_metrics = {}
    
    # Знайти всі mlflow_accuracy метрики
    accuracy_pattern = r'mlflow_accuracy\{([^}]+)\} (\d+\.?\d*)'
    accuracy_matches = re.findall(accuracy_pattern, metrics_text)
    
    for labels, value in accuracy_matches:
        # Парсити labels
        label_dict = {}
        for label in labels.split(','):
            if '=' in label:
                key, val = label.split('=', 1)
                label_dict[key.strip()] = val.strip('"')
        
        run_id = label_dict.get('run_id', 'unknown')
        experiment = label_dict.get('experiment', 'unknown')
        
        if run_id not in mlflow_metrics:
            mlflow_metrics[run_id] = {
                'experiment': experiment,
                'accuracy': None,
                'loss': None
            }
        
        mlflow_metrics[run_id]['accuracy'] = float(value)
    
    # Знайти всі mlflow_loss метрики
    loss_pattern = r'mlflow_loss\{([^}]+)\} (\d+\.?\d*)'
    loss_matches = re.findall(loss_pattern, metrics_text)
    
    for labels, value in loss_matches:
        # Парсити labels
        label_dict = {}
        for label in labels.split(','):
            if '=' in label:
                key, val = label.split('=', 1)
                label_dict[key.strip()] = val.strip('"')
        
        run_id = label_dict.get('run_id', 'unknown')
        
        if run_id in mlflow_metrics:
            mlflow_metrics[run_id]['loss'] = float(value)
    
    return mlflow_metrics

def display_metrics(mlflow_metrics):
    """Відобразити метрики в табличному вигляді"""
    if not mlflow_metrics:
        print("❌ MLflow метрики не знайдено")
        return
    
    print("\n📊 MLflow Метрики з PushGateway")
    print("=" * 80)
    print(f"{'Run ID':<40} {'Experiment':<30} {'Accuracy':<10} {'Loss':<10}")
    print("-" * 80)
    
    for run_id, metrics in mlflow_metrics.items():
        experiment = metrics['experiment'][:28] + "..." if len(metrics['experiment']) > 30 else metrics['experiment']
        accuracy = f"{metrics['accuracy']:.4f}" if metrics['accuracy'] is not None else "N/A"
        loss = f"{metrics['loss']:.4f}" if metrics['loss'] is not None else "N/A"
        
        print(f"{run_id:<40} {experiment:<30} {accuracy:<10} {loss:<10}")
    
    print("-" * 80)
    print(f"📈 Всього експериментів: {len(mlflow_metrics)}")
    
    # Знайти найкращий результат
    if mlflow_metrics:
        best_run = max(mlflow_metrics.items(), key=lambda x: x[1]['accuracy'] if x[1]['accuracy'] is not None else 0)
        print(f"🏆 Найкращий результат: {best_run[0]} (Accuracy: {best_run[1]['accuracy']:.4f})")

def main():
    print("🔍 Отримання метрик з PushGateway...")
    
    metrics_text = get_metrics()
    if not metrics_text:
        return
    
    print("✅ Метрики отримано")
    
    mlflow_metrics = parse_mlflow_metrics(metrics_text)
    display_metrics(mlflow_metrics)
    
    print(f"\n🌐 PushGateway доступний на: http://localhost:9091")
    print(f"📊 Всі метрики: http://localhost:9091/metrics")

if __name__ == "__main__":
    main()
