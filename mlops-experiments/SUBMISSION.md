# 📋 Інструкції для здачі завдання Lesson 8-9

## ✅ Що створено

### 1. ArgoCD додатки для MLflow інфраструктури
- **MinIO** (`argocd/applications/minio.yaml`) - для зберігання артефактів MLflow
- **PostgreSQL** (`argocd/applications/postgres.yaml`) - для зберігання метаданих експериментів
- **MLflow** (`argocd/applications/mlflow.yaml`) - Tracking Server з інтеграцією MinIO та PostgreSQL
- **PushGateway** (`argocd/applications/pushgateway.yaml`) - для відправки метрик в Prometheus

### 2. Python скрипт для експериментів
- **train_and_push.py** - проводить 5 експериментів з різними параметрами
- Логує результати в MLflow
- Відправляє метрики в PushGateway
- Автоматично вибирає найкращу модель

### 3. Документація
- **README.md** - детальні інструкції з використання
- **grafana-queries.md** - приклади запитів для Grafana
- **deploy.sh** - скрипт швидкого розгортання

## 🚀 Як запустити

### 1. Розгортання інфраструктури
```bash
# Швидкий спосіб
./deploy.sh

# Або вручну
kubectl apply -f argocd/applications/minio.yaml
kubectl apply -f argocd/applications/postgres.yaml
kubectl apply -f argocd/applications/mlflow.yaml
kubectl apply -f argocd/applications/pushgateway.yaml
```

### 2. Налаштування доступу
```bash
# Port-forward для всіх сервісів
./start_port_forward.sh

# Або вручну
kubectl port-forward svc/mlflow -n application 5000:80 &
kubectl port-forward svc/prometheus-pushgateway -n monitoring 9091:9091 &
```

### 3. Запуск експериментів
```bash
cd experiments
pip install -r requirements.txt
export MLFLOW_TRACKING_URI="http://localhost:5000"
export PUSHGATEWAY_URL="http://localhost:9091"
python train_and_push.py
```

## 📊 Перевірка результатів

### MLflow UI
- Відкрийте: http://localhost:5000
- Перейдіть до експерименту "iris_classification_experiments"
- Перегляньте метрики та артефакти

### PushGateway
- Відкрийте: http://localhost:9091
- Перегляньте відправлені метрики з мітками

### Grafana (якщо встановлена)
- Відкрийте: http://localhost:3000
- Перейдіть до Explore → Prometheus
- Використовуйте запити з `grafana-queries.md`

## 🔍 Перевірка в кластері

### Статус подів
```bash
kubectl get pods -n application
kubectl get pods -n monitoring
```

### Статус сервісів
```bash
kubectl get svc -n application
kubectl get svc -n monitoring
```

### ArgoCD додатки
```bash
kubectl get applications -n infra-tools
```

## 📁 Структура проєкту

```
mlops-experiments/
├── argocd/
│   ├── applications/
│   │   ├── mlflow.yaml          # MLflow Tracking Server
│   │   ├── minio.yaml           # MinIO для артефактів
│   │   ├── postgres.yaml        # PostgreSQL для метаданих
│   │   └── pushgateway.yaml     # Prometheus PushGateway
│   └── namespaces/
│       └── monitoring.yaml      # Namespace для моніторингу
├── experiments/
│   ├── train_and_push.py        # Скрипт експериментів
│   └── requirements.txt         # Python залежності
├── best_model/                  # Найкраща модель (створюється автоматично)
├── deploy.sh                    # Скрипт розгортання
├── grafana-queries.md           # Приклади запитів Grafana
├── README.md                    # Основна документація
└── SUBMISSION.md                # Цей файл
```

## 🎯 Ключові особливості

### 1. MLflow інтеграція
- ✅ Backend Store: PostgreSQL
- ✅ Artifact Store: MinIO S3
- ✅ Автоматичне логування параметрів та метрик
- ✅ Збереження моделей як артефактів

### 2. Prometheus PushGateway
- ✅ Відправка метрик з мітками run_id
- ✅ Метрики: mlflow_accuracy, mlflow_loss
- ✅ Інтеграція з Grafana

### 3. ArgoCD GitOps
- ✅ Декларативне розгортання всіх сервісів
- ✅ Автоматична синхронізація з Git
- ✅ Namespace management

### 4. Автоматизація
- ✅ Автоматичний вибір найкращої моделі
- ✅ Збереження найкращої моделі локально
- ✅ Скрипт швидкого розгортання

## 📸 Скриншоти для здачі

### 1. MLflow UI
- Експеримент "iris_classification_experiments"
- Список запусків з метриками
- Деталі найкращого запуску

### 2. PushGateway UI
- Метрики mlflow_accuracy та mlflow_loss
- Мітки з параметрами експериментів

### 3. Grafana Explore (якщо доступна)
- Запити Prometheus для метрик
- Графіки точності та втрат

### 4. ArgoCD UI
- Статус всіх додатків
- Синхронізація з Git

## 🔧 Troubleshooting

### Проблема: MLflow не доступний
```bash
kubectl logs -l app=mlflow -n application
kubectl describe pod -l app=mlflow -n application
```

### Проблема: PushGateway не відповідає
```bash
kubectl logs -l app=pushgateway -n monitoring
kubectl describe pod -l app=pushgateway -n monitoring
```

### Проблема: Скрипт не може підключитися
```bash
# Перевірка доступності
curl http://localhost:5000/health
curl http://localhost:9091/metrics
```

## 📋 Чекліст для здачі

- [ ] Створена гілка `lesson-8-9`
- [ ] Всі файли закомічені
- [ ] ArgoCD додатки розгорнуті
- [ ] MLflow доступний через port-forward
- [ ] PushGateway доступний через port-forward
- [ ] Експерименти запущені успішно
- [ ] Найкраща модель збережена в `best_model/`
- [ ] Скриншоти MLflow UI зроблені
- [ ] Скриншоти PushGateway UI зроблені
- [ ] Скриншоти Grafana (якщо доступна) зроблені
- [ ] README.md містить всі необхідні інструкції
- [ ] .zip архів створено та завантажено в LMS

## 🎉 Готово!

Проєкт повністю готовий до здачі. Всі компоненти налаштовані для роботи з MLflow, Prometheus та Grafana. Скрипт автоматично проводить експерименти та відправляє метрики в PushGateway.

**Успішної здачі завдання!** 🚀
