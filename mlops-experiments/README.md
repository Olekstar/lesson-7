# MLOps Experiments - MLflow + Prometheus + Grafana

Цей проєкт демонструє повний цикл MLOps з трекінгом експериментів через MLflow, моніторингом через Prometheus PushGateway та візуалізацією в Grafana.

## 🎯 Мета проєкту

- Провести трекінг ML-експериментів через MLflow
- Логувати параметри, метрики, артефакти
- Автоматично вибрати кращу модель
- Вивести ключові метрики експерименту в Grafana через PushGateway
- Розгорнути всі сервіси декларативно через ArgoCD

## 📁 Структура проєкту

```
mlops-experiments/
├── argocd/
│   └── applications/
│       ├── mlflow.yaml          # MLflow Tracking Server
│       ├── minio.yaml           # MinIO для артефактів
│       ├── postgres.yaml        # PostgreSQL для метаданих
│       └── pushgateway.yaml     # Prometheus PushGateway
├── experiments/
│   ├── train_and_push.py        # Скрипт експериментів
│   └── requirements.txt         # Python залежності
├── best_model/                  # Найкраща модель (створюється автоматично)
│   ├── best_model.pkl
│   └── metadata.json
└── README.md
```

## 🚀 Швидкий старт

### 1. Розгортання інфраструктури через ArgoCD

#### Передумови
- EKS кластер розгорнутий
- ArgoCD встановлений та налаштований
- kubectl налаштований для роботи з кластером

#### Розгортання сервісів

```bash
# Клонування репозиторію
git clone <your-repo-url>
cd mlops-experiments

# Застосування ArgoCD додатків
kubectl apply -f argocd/applications/minio.yaml
kubectl apply -f argocd/applications/postgres.yaml
kubectl apply -f argocd/applications/mlflow.yaml
kubectl apply -f argocd/applications/pushgateway.yaml
```

### 2. Перевірка розгортання

```bash
# Перевірка подів
kubectl get pods -n application
kubectl get pods -n monitoring

# Перевірка сервісів
kubectl get svc -n application
kubectl get svc -n monitoring

# Перевірка ArgoCD додатків
kubectl get applications -n infra-tools
```

### 3. Налаштування доступу

#### MLflow UI
```bash
# Port-forward для MLflow
kubectl port-forward svc/mlflow -n application 5000:80

# Відкрити в браузері: http://localhost:5000
```

#### Prometheus PushGateway
```bash
# Port-forward для PushGateway
kubectl port-forward svc/prometheus-pushgateway -n monitoring 9091:9091

# Відкрити в браузері: http://localhost:9091
```

#### Grafana (якщо встановлена)
```bash
# Port-forward для Grafana
kubectl port-forward svc/grafana -n monitoring 3000:80

# Відкрити в браузері: http://localhost:3000
```

## 🧪 Запуск експериментів

### Встановлення залежностей

```bash
cd experiments
pip install -r requirements.txt
```

### Запуск скрипта експериментів

```bash
# Встановлення змінних середовища
export MLFLOW_TRACKING_URI="http://localhost:5000"
export PUSHGATEWAY_URL="http://localhost:9091"

# Запуск експериментів
python train_and_push.py
```

### Що робить скрипт

1. **Завантажує датасет Iris** - класичний датасет для класифікації
2. **Проводить 5 експериментів** з різними параметрами:
   - learning_rate: 0.01, 0.05, 0.1, 0.15, 0.2
   - epochs: 50, 100, 150, 200, 250
   - n_estimators: 10, 20, 30, 40, 50
   - max_depth: 3, 5, 7, 10, 15

3. **Для кожного експерименту**:
   - Логує параметри та метрики в MLflow
   - Зберігає модель як артефакт
   - Відправляє accuracy та loss в PushGateway з мітками run_id

4. **Після завершення**:
   - Знаходить запуск з найкращою accuracy
   - Копіює модель в локальну директорію `best_model/`

## 📊 Перегляд результатів

### MLflow UI

1. Відкрийте http://localhost:5000
2. Перейдіть до експерименту "iris_classification_experiments"
3. Порівняйте метрики різних запусків
4. Перегляньте артефакти моделей

### Grafana Explore

1. Відкрийте Grafana: http://localhost:3000
2. Перейдіть до **Explore** → **Prometheus**
3. Запитуйте метрики:
   ```
   mlflow_accuracy
   mlflow_loss
   ```

#### Приклади запитів Prometheus

```promql
# Середня точність всіх експериментів
avg(mlflow_accuracy)

# Найкраща точність
max(mlflow_accuracy)

# Точність за параметрами
mlflow_accuracy{learning_rate="0.1"}

# Графік точності в часі
mlflow_accuracy
```

### PushGateway UI

1. Відкрийте http://localhost:9091
2. Перегляньте відправлені метрики
3. Перевірте мітки (labels) для кожного експерименту

## 🔧 Налаштування та конфігурація

### Змінні середовища

```bash
# MLflow
export MLFLOW_TRACKING_URI="http://localhost:5000"

# PushGateway
export PUSHGATEWAY_URL="http://localhost:9091"

# MinIO (для артефактів)
export AWS_ACCESS_KEY_ID="minioadmin"
export AWS_SECRET_ACCESS_KEY="minioadmin123"
export MLFLOW_S3_ENDPOINT_URL="http://localhost:9000"
```

### Налаштування MLflow

MLflow налаштований для роботи з:
- **Backend Store**: PostgreSQL (зберігає метадані експериментів)
- **Artifact Store**: MinIO S3 (зберігає моделі та артефакти)

### Налаштування PushGateway

PushGateway налаштований для:
- Зберігання метрик в пам'яті
- Retention time: 24 години
- Job name: `mlflow_experiments`

## 🐛 Troubleshooting

### Проблема: MLflow не доступний

```bash
# Перевірка статусу подів
kubectl get pods -n application

# Перевірка логів
kubectl logs -l app=mlflow -n application

# Перевірка сервісів
kubectl get svc -n application
```

### Проблема: PushGateway не відповідає

```bash
# Перевірка статусу подів
kubectl get pods -n monitoring

# Перевірка логів
kubectl logs -l app=pushgateway -n monitoring

# Перевірка сервісів
kubectl get svc -n monitoring
```

### Проблема: Скрипт не може підключитися

```bash
# Перевірка доступності сервісів
curl http://localhost:5000/health
curl http://localhost:9091/metrics

# Перевірка змінних середовища
echo $MLFLOW_TRACKING_URI
echo $PUSHGATEWAY_URL
```

### Проблема: ArgoCD не синхронізується

```bash
# Перевірка статусу додатків
kubectl get applications -n infra-tools

# Синхронізація вручну
kubectl patch application mlflow -n infra-tools --type merge -p '{"operation":{"sync":{}}}'
```

## 📈 Моніторинг та метрики

### Метрики в Prometheus

- `mlflow_accuracy` - точність моделі
- `mlflow_loss` - втрати моделі

### Мітки (Labels)

- `run_id` - унікальний ідентифікатор запуску
- `learning_rate` - швидкість навчання
- `epochs` - кількість епох
- `n_estimators` - кількість оцінювачів
- `max_depth` - максимальна глибина

### Grafana Dashboard

Створіть dashboard з графіками:
1. **Accuracy over time** - динаміка точності
2. **Loss comparison** - порівняння втрат
3. **Parameter impact** - вплив параметрів на результати

## 🔄 GitOps процес

ArgoCD автоматично синхронізується з Git репозиторієм:

1. Змініть конфігурацію в `argocd/applications/`
2. Закомітьте зміни: `git commit -am "Update configuration"`
3. Відправте в репозиторій: `git push origin main`
4. ArgoCD автоматично оновить ресурси в кластері

## 📚 Корисні посилання

- [MLflow Documentation](https://mlflow.org/docs/latest/index.html)
- [Prometheus PushGateway](https://github.com/prometheus/pushgateway)
- [ArgoCD Documentation](https://argo-cd.readthedocs.io/)
- [Grafana Documentation](https://grafana.com/docs/)
- [Kubernetes Documentation](https://kubernetes.io/docs/)

## 🤝 Внесок у проєкт

1. Fork репозиторію
2. Створіть feature branch: `git checkout -b feature/new-feature`
3. Закомітьте зміни: `git commit -am 'Add new feature'`
4. Відправте в branch: `git push origin feature/new-feature`
5. Створіть Pull Request

## 📄 Ліцензія

Цей проєкт розповсюджується під ліцензією MIT. Дивіться файл `LICENSE` для деталей.

## 👥 Автори

- **Oleksandr Starovit** - MLOps Engineer
- **GoIT** - Educational Platform

---

**Примітка**: Цей проєкт створений в навчальних цілях для демонстрації MLOps практик з використанням MLflow, Prometheus та Grafana.
