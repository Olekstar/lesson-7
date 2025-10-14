# MLOps Experiments з MLflow та Prometheus

Цей проєкт демонструє повний цикл MLOps з використанням MLflow для трекінгу експериментів та Prometheus PushGateway для моніторингу метрик.

## 🏗️ Архітектура

Проєкт включає наступні компоненти:

- **MLflow Tracking Server** - для логування експериментів, параметрів та метрик
- **PostgreSQL** - база даних для зберігання метаданих експериментів
- **MinIO** - S3-сумісне сховище для артефактів (моделей)
- **Prometheus PushGateway** - для збору метрик з експериментів
- **Grafana** - для візуалізації метрик

## 📁 Структура проєкту

```
mlops-experiments/
├── argocd/
│   └── applications/
│       ├── mlflow.yaml          # MLflow Tracking Server
│       ├── minio.yaml           # MinIO S3-сховище
│       ├── postgres.yaml        # PostgreSQL база даних
│       └── pushgateway.yaml     # Prometheus PushGateway
├── experiments/
│   ├── train_and_push.py        # Скрипт для проведення експериментів
│   └── requirements.txt         # Python залежності
├── best_model/                  # Найкраща модель (створюється після запуску)
└── README.md                    # Цей файл
```

## 🚀 Розгортання інфраструктури

### 1. Розгортання через ArgoCD

Всі сервіси розгортаються декларативно через ArgoCD Applications:

```bash
# Перевірте, що ArgoCD доступний
kubectl get applications -n infra-tools

# Якщо потрібно, створіть Applications вручну
kubectl apply -f argocd/applications/
```

### 2. Перевірка статусу розгортання

```bash
# Перевірте статус подів
kubectl get pods -n application
kubectl get pods -n monitoring

# Перевірте сервіси
kubectl get svc -n application
kubectl get svc -n monitoring
```

## 🔧 Налаштування локального середовища

### 1. Створення віртуального середовища

```bash
cd experiments/
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# або
venv\Scripts\activate     # Windows
```

### 2. Встановлення залежностей

```bash
pip install -r requirements.txt
```

### 3. Створення .env файлу

Створіть файл `.env` в директорії `experiments/`:

```env
MLFLOW_TRACKING_URI=http://localhost:5000
AWS_ACCESS_KEY_ID=minio
AWS_SECRET_ACCESS_KEY=minio123
MLFLOW_S3_ENDPOINT_URL=http://localhost:9000
MLFLOW_BACKEND_STORE_URI=postgresql://mlflow:mlflowpass@mlflow-postgres-postgresql.application.svc.cluster.local:5432/mlflow
```

## 🌐 Налаштування port-forward

Для доступу до сервісів у кластері налаштуйте port-forward:

```bash
# MLflow UI
kubectl port-forward svc/mlflow 5000:5000 -n application

# MinIO (опціонально, для перевірки)
kubectl port-forward svc/minio 9000:9000 -n application

# PushGateway
kubectl port-forward svc/pushgateway 9091:9091 -n monitoring

# PostgreSQL (опціонально, для перевірки)
kubectl port-forward svc/mlflow-postgres-postgresql 5432:5432 -n application
```

## 🧪 Запуск експериментів

### 1. Запуск скрипту

```bash
cd experiments/
python train_and_push.py
```

### 2. Що робить скрипт

Скрипт `train_and_push.py` виконує наступні дії:

1. **Завантажує датасет Iris** - стандартний датасет для класифікації
2. **Проводить 6 експериментів** з різними параметрами:
   - learning_rate: 0.001, 0.01, 0.05, 0.1
   - epochs: 50, 100, 200
3. **Для кожного експерименту**:
   - Логує параметри в MLflow
   - Тренує модель LogisticRegression
   - Обчислює метрики (accuracy, loss)
   - Логує метрики в MLflow
   - Зберігає модель як артефакт
   - Відправляє метрики в PushGateway
4. **Знаходить найкращу модель** за accuracy
5. **Зберігає найкращу модель** в директорію `best_model/`

### 3. Очікувані результати

Після успішного запуску ви побачите:

```
🔄 Експеримент 1/6: learning_rate=0.01, epochs=50
📈 Accuracy: 0.9667, Loss: 0.1234
✅ Метрики відправлено в PushGateway для run_id: abc123...

...

🏆 Найкращий результат:
   Run ID: def456...
   Learning Rate: 0.01
   Epochs: 100
   Accuracy: 0.9667
   Loss: 0.0987

✅ Найкраща модель збережена в best_model/
```

## 📊 Перегляд результатів

### 1. MLflow UI

Відкрийте браузер і перейдіть на:
```
http://localhost:5000
```

У MLflow UI ви зможете:

- Переглянути всі експерименти
- Порівняти метрики між різними runs
- Завантажити моделі
- Переглянути параметри кожного експерименту

### 2. Grafana метрики

У Grafana перейдіть до **Explore** → **Prometheus** і виконайте запити:

```promql
# Метрика accuracy
mlflow_accuracy

# Метрика loss
mlflow_loss

# Метрики з мітками
mlflow_accuracy{experiment="Iris Classification Experiments"}
```

### 3. PushGateway UI

Для перевірки метрик безпосередньо в PushGateway:
```
http://localhost:9091
```

## 🔍 Перевірка роботи системи

### 1. Перевірка MLflow

```bash
# Перевірте логи MLflow
kubectl logs -n application deployment/mlflow

# Перевірте доступність
curl http://localhost:5000/health
```

### 2. Перевірка PostgreSQL

```bash
# Підключення до бази
psql "postgresql://mlflow:mlflowpass@localhost:5432/mlflow"

# Перевірка таблиць
\dt

# Перевірка експериментів
SELECT * FROM experiments;
```

### 3. Перевірка MinIO

```bash
# Перевірка bucket
curl http://localhost:9000/mlflow-artifacts/
```

### 4. Перевірка PushGateway

```bash
# Перевірка метрик
curl http://localhost:9091/metrics
```

## 🛠️ Усунення неполадок

### Проблема: MLflow не підключається до PostgreSQL

**Рішення:**
1. Перевірте, що PostgreSQL запущений: `kubectl get pods -n application`
2. Перевірте логи PostgreSQL: `kubectl logs -n application deployment/mlflow-postgres-postgresql`
3. Перевірте з'єднання: `kubectl port-forward svc/mlflow-postgres-postgresql 5432:5432 -n application`

### Проблема: Моделі не зберігаються в MinIO

**Рішення:**
1. Перевірте, що MinIO запущений: `kubectl get pods -n application`
2. Перевірте bucket: `kubectl port-forward svc/minio 9000:9000 -n application`
3. Перевірте змінні середовища в MLflow: `kubectl describe deployment mlflow -n application`

### Проблема: Метрики не відправляються в PushGateway

**Рішення:**
1. Перевірте, що PushGateway запущений: `kubectl get pods -n monitoring`
2. Перевірте port-forward: `kubectl port-forward svc/pushgateway 9091:9091 -n monitoring`
3. Перевірте доступність: `curl http://localhost:9091/metrics`

## 📈 Розширення функціональності

### Додавання нових метрик

Для додавання нових метрик відредагуйте `train_and_push.py`:

```python
# Додайте нову метрику
f1_score = f1_score(y_test, y_pred, average='weighted')
mlflow.log_metric("f1_score", f1_score)

# Відправте в PushGateway
metrics_data += f'mlflow_f1_score{{run_id="{run.info.run_id}"}} {f1_score}\n'
```

### Додавання нових параметрів

```python
# Додайте новий параметр
mlflow.log_param("test_size", 0.2)
mlflow.log_param("random_state", 42)
```

### Використання інших моделей

```python
from sklearn.ensemble import RandomForestClassifier

# Замініть LogisticRegression на RandomForest
model = RandomForestClassifier(
    n_estimators=100,
    random_state=42
)
```

## 📚 Корисні посилання

- [MLflow Documentation](https://mlflow.org/docs/latest/index.html)
- [Prometheus PushGateway](https://prometheus.io/docs/instrumenting/pushing/)
- [ArgoCD Documentation](https://argo-cd.readthedocs.io/)
- [Kubernetes Port Forwarding](https://kubernetes.io/docs/tasks/access-application-cluster/port-forward-access-application-cluster/)

## 🎯 Наступні кроки

1. **Додайте автоматичне тестування** моделей
2. **Налаштуйте CI/CD pipeline** для автоматичного деплою
3. **Додайте моніторинг** продуктивності моделей
4. **Реалізуйте A/B тестування** різних версій моделей
5. **Додайте алерти** в Grafana для критичних метрик