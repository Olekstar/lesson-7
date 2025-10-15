# AIOps Quality Project

**AIOps Quality Project** - це комплексна система для прогнозування якості коду з використанням машинного навчання, розгорнута в Kubernetes з GitOps підходом.

## 🎯 Мета проекту

Створити повноцінну AIOps систему, яка:
- **Прогнозує якість коду** на основі метрик (складність, покриття тестами, технічний борг тощо)
- **Автоматично перетреновує моделі** при зміні даних
- **Моніторить продуктивність** через Prometheus та Grafana
- **Розгортається через GitOps** з ArgoCD
- **Інтегрується з CI/CD** через GitLab

## 🏗️ Архітектура

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   GitLab CI     │───▶│   ArgoCD        │───▶│   Kubernetes    │
│   (CI/CD)       │    │   (GitOps)      │    │   (Deployment)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI       │◀───│   Prometheus    │───▶│   Grafana       │
│   (Inference)   │    │   (Metrics)     │    │   (Dashboards)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │
         ▼
┌─────────────────┐
│   Retrain       │
│   Service       │
└─────────────────┘
```

## 📁 Структура проекту

```
aiops-quality-project/
├── app/
│   └── main.py                 # FastAPI інференс сервіс
├── model/
│   └── train.py                # Скрипт для retrain моделі
├── helm/
│   ├── Chart.yaml              # Helm чарт
│   └── values.yaml             # Конфігурація Helm
├── argocd/
│   └── application.yaml        # ArgoCD Application
├── .gitlab-ci.yml              # GitLab CI/CD пайплайн
├── grafana/
│   └── dashboards.json         # Grafana дашборди
├── prometheus/
│   └── additionalScrapeConfigs.yaml  # Prometheus конфігурація
├── Dockerfile.inference        # Docker для інференсу
├── Dockerfile.retrain          # Docker для retrain
├── requirements.txt            # Python залежності
└── README.md                   # Цей файл
```

## 🚀 Швидкий старт

### Передумови

1. **Kubernetes кластер** (EKS, GKE, AKS або локальний)
2. **ArgoCD** розгорнутий в кластері
3. **Prometheus + Grafana** для моніторингу
4. **GitLab** репозиторій з CI/CD
5. **Docker Registry** для зберігання образів

### 1. Клонування репозиторію

```bash
git clone https://github.com/example/aiops-quality-project.git
cd aiops-quality-project
```

### 2. Налаштування змінних середовища

Створіть файл `.env`:

```env
# Model settings
MODEL_PATH=/app/model/best_model.pkl
MODEL_VERSION=1.0.0

# Service URLs
RETRAIN_SERVICE_URL=http://retrain-service:8001/retrain
PUSHGATEWAY_URL=http://pushgateway:9091

# ArgoCD settings
ARGOCD_URL=https://argocd.example.com
ARGOCD_TOKEN=your-argocd-token

# GitLab settings
CI_REGISTRY=registry.gitlab.com
CI_REGISTRY_USER=your-username
CI_REGISTRY_PASSWORD=your-token
```

### 3. Розгортання через ArgoCD

```bash
# Додавання репозиторію в ArgoCD
argocd repo add https://github.com/example/aiops-quality-project.git

# Створення Application
kubectl apply -f argocd/application.yaml

# Перевірка статусу
argocd app get aiops-quality-project
```

### 4. Перевірка розгортання

```bash
# Перевірка подів
kubectl get pods -n aiops-quality

# Перевірка сервісів
kubectl get svc -n aiops-quality

# Перевірка ingress
kubectl get ingress -n aiops-quality
```

## 🔧 Компоненти системи

### FastAPI Inference Service

**Призначення**: Прогнозування якості коду на основі метрик

**Особливості**:
- REST API для прогнозування
- Prometheus метрики
- Health checks
- Автоматичне масштабування

**API Endpoints**:
- `POST /predict` - Прогнозування якості коду
- `GET /health` - Перевірка здоров'я
- `GET /metrics` - Prometheus метрики
- `POST /retrain` - Запуск retrain

### Model Training Service

**Призначення**: Перетренування моделі з новими даними

**Особливості**:
- Автоматичне тренування RandomForest моделі
- Валідація моделі
- Збереження метрик в Prometheus
- API для запуску тренування

### GitOps з ArgoCD

**Призначення**: Автоматичне розгортання через Git

**Особливості**:
- Декларативне управління
- Автоматична синхронізація
- Rollback можливості
- Multi-environment підтримка

### CI/CD з GitLab

**Призначення**: Автоматизація збірки та розгортання

**Етапи пайплайну**:
1. **Build** - Збірка Docker образів
2. **Test** - Unit та integration тести
3. **Security** - Сканування безпеки
4. **Deploy** - Розгортання в staging/production
5. **Retrain** - Перетренування моделі

## 📊 Моніторинг

### Prometheus метрики

- `inference_requests_total` - Кількість запитів
- `inference_request_duration_seconds` - Час відповіді
- `prediction_score` - Розподіл прогнозів
- `model_training_r2_score` - Якість моделі

### Grafana дашборди

- **Service Health** - Статус сервісів
- **Request Rate** - Навантаження
- **Response Time** - Продуктивність
- **Prediction Distribution** - Розподіл прогнозів
- **Resource Usage** - Використання ресурсів

### Алерти

- Service Down - Критичний
- High Latency - Попередження
- High Error Rate - Попередження
- Low Prediction Score - Попередження
- High Resource Usage - Попередження

## 🧪 Тестування

### Unit тести

```bash
pytest app/tests/ -v --cov=app
```

### Integration тести

```bash
pytest tests/integration/ -v
```

### Performance тести

```bash
locust -f tests/performance/locustfile.py --host=https://aiops-quality.example.com
```

## 🔄 Retrain процес

### Автоматичний retrain

```bash
# Через API
curl -X POST https://aiops-quality.example.com/retrain

# Через GitLab CI
# Ручний запуск job "retrain-model"
```

### Ручний retrain

```bash
# Локально
python model/train.py train

# В Kubernetes
kubectl exec -it deployment/retrain-service -- python train.py train
```

## 🛠️ Розробка

### Локальна розробка

```bash
# Встановлення залежностей
pip install -r requirements.txt

# Запуск FastAPI
cd app
python main.py

# Запуск retrain сервісу
cd model
python train.py
```

### Docker розробка

```bash
# Збірка образів
docker build -f Dockerfile.inference -t aiops-quality-project .
docker build -f Dockerfile.retrain -t aiops-quality-project-retrain .

# Запуск локально
docker run -p 8000:8000 aiops-quality-project
docker run -p 8001:8001 aiops-quality-project-retrain
```

## 📈 Масштабування

### Horizontal Pod Autoscaling

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: aiops-quality-project
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: aiops-quality-project
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

### Vertical Pod Autoscaling

```yaml
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: aiops-quality-project
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: aiops-quality-project
  updatePolicy:
    updateMode: "Auto"
```

## 🔐 Безпека

### RBAC

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: aiops-quality-project
rules:
- apiGroups: [""]
  resources: ["pods", "services"]
  verbs: ["get", "list", "watch"]
```

### Network Policies

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: aiops-quality-project
spec:
  podSelector:
    matchLabels:
      app: aiops-quality-project
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: monitoring
    ports:
    - protocol: TCP
      port: 8000
```

## 🚨 Troubleshooting

### Проблема: Сервіс не запускається

```bash
# Перевірка логів
kubectl logs -f deployment/aiops-quality-project -n aiops-quality

# Перевірка подів
kubectl describe pod -l app=aiops-quality-project -n aiops-quality

# Перевірка ресурсів
kubectl top pods -n aiops-quality
```

### Проблема: Модель не завантажується

```bash
# Перевірка PersistentVolume
kubectl get pv,pvc -n aiops-quality

# Перевірка монтування
kubectl exec -it deployment/aiops-quality-project -n aiops-quality -- ls -la /app/model/
```

### Проблема: ArgoCD не синхронізується

```bash
# Перевірка Application
argocd app get aiops-quality-project

# Синхронізація вручну
argocd app sync aiops-quality-project

# Перевірка репозиторію
argocd repo get https://github.com/example/aiops-quality-project.git
```

## 📚 Корисні посилання

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [ArgoCD Documentation](https://argo-cd.readthedocs.io/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [GitLab CI/CD Documentation](https://docs.gitlab.com/ee/ci/)
- [Kubernetes Documentation](https://kubernetes.io/docs/)

## 🤝 Внесок у проект

1. Fork репозиторій
2. Створіть feature branch (`git checkout -b feature/amazing-feature`)
3. Commit зміни (`git commit -m 'Add amazing feature'`)
4. Push в branch (`git push origin feature/amazing-feature`)
5. Створіть Pull Request

## 📄 Ліцензія

Цей проект ліцензовано під MIT License - дивіться файл [LICENSE](LICENSE) для деталей.

## 👥 Команда

- **Lead Developer**: AIOps Team
- **ML Engineer**: Data Science Team
- **DevOps Engineer**: Platform Team
- **QA Engineer**: Quality Assurance Team

## 📞 Підтримка

При виникненні проблем:
1. Перевірте [Troubleshooting](#-troubleshooting) секцію
2. Створіть [Issue](https://github.com/example/aiops-quality-project/issues)
3. Зверніться до команди через Slack: #aiops-support

---

**AIOps Quality Project** - Роблячи якість коду передбачуваною! 🚀
