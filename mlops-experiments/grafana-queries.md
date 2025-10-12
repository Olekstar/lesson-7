# Grafana Queries для MLOps Experiments

Цей файл містить приклади запитів Prometheus для Grafana dashboard.

## 📊 Основні метрики

### Точність моделі
```promql
# Поточна точність всіх експериментів
mlflow_accuracy

# Середня точність
avg(mlflow_accuracy)

# Найкраща точність
max(mlflow_accuracy)

# Точність за параметрами
mlflow_accuracy{learning_rate="0.1"}
mlflow_accuracy{n_estimators="30"}
```

### Втрати моделі
```promql
# Поточні втрати всіх експериментів
mlflow_loss

# Середні втрати
avg(mlflow_loss)

# Найменші втрати
min(mlflow_loss)

# Втрати за параметрами
mlflow_loss{learning_rate="0.1"}
mlflow_loss{max_depth="10"}
```

## 🔍 Аналіз параметрів

### Вплив learning_rate на точність
```promql
# Точність за learning_rate
mlflow_accuracy{learning_rate="0.01"}
mlflow_accuracy{learning_rate="0.05"}
mlflow_accuracy{learning_rate="0.1"}
mlflow_accuracy{learning_rate="0.15"}
mlflow_accuracy{learning_rate="0.2"}
```

### Вплив n_estimators на точність
```promql
# Точність за n_estimators
mlflow_accuracy{n_estimators="10"}
mlflow_accuracy{n_estimators="20"}
mlflow_accuracy{n_estimators="30"}
mlflow_accuracy{n_estimators="40"}
mlflow_accuracy{n_estimators="50"}
```

### Вплив max_depth на точність
```promql
# Точність за max_depth
mlflow_accuracy{max_depth="3"}
mlflow_accuracy{max_depth="5"}
mlflow_accuracy{max_depth="7"}
mlflow_accuracy{max_depth="10"}
mlflow_accuracy{max_depth="15"}
```

## 📈 Динамічний аналіз

### Точність в часі
```promql
# Графік точності всіх експериментів
mlflow_accuracy

# Графік втрат всіх експериментів
mlflow_loss
```

### Порівняння експериментів
```promql
# Точність vs Втрати (scatter plot)
mlflow_accuracy
mlflow_loss
```

## 🎯 Фільтрація та групування

### Топ-3 найкращих експериментів
```promql
# Найкращі експерименти за точністю
topk(3, mlflow_accuracy)
```

### Експерименти з високою точністю
```promql
# Експерименти з точністю > 0.95
mlflow_accuracy > 0.95
```

### Експерименти з низькими втратами
```promql
# Експерименти з втратами < 0.1
mlflow_loss < 0.1
```

## 📊 Статистичний аналіз

### Середні показники
```promql
# Середня точність
avg(mlflow_accuracy)

# Середні втрати
avg(mlflow_loss)

# Стандартне відхилення точності
stddev(mlflow_accuracy)
```

### Квантилі
```promql
# 95-й перцентиль точності
quantile(0.95, mlflow_accuracy)

# 25-й перцентиль втрат
quantile(0.25, mlflow_loss)
```

## 🔄 Агрегація за параметрами

### Середня точність за learning_rate
```promql
# Групування за learning_rate
avg by (learning_rate) (mlflow_accuracy)
```

### Середня точність за n_estimators
```promql
# Групування за n_estimators
avg by (n_estimators) (mlflow_accuracy)
```

### Середня точність за max_depth
```promql
# Групування за max_depth
avg by (max_depth) (mlflow_accuracy)
```

## 📋 Табличний вигляд

### Всі метрики з мітками
```promql
# Повна інформація про експерименти
mlflow_accuracy
mlflow_loss
```

### Сортування за точністю
```promql
# Сортування за точністю (descending)
sort_desc(mlflow_accuracy)
```

## 🎨 Рекомендації для Dashboard

### 1. Overview Panel
- `max(mlflow_accuracy)` - найкраща точність
- `avg(mlflow_accuracy)` - середня точність
- `count(mlflow_accuracy)` - кількість експериментів

### 2. Time Series Panel
- `mlflow_accuracy` - точність в часі
- `mlflow_loss` - втрати в часі

### 3. Bar Chart Panel
- `avg by (learning_rate) (mlflow_accuracy)` - точність за learning_rate
- `avg by (n_estimators) (mlflow_accuracy)` - точність за n_estimators

### 4. Table Panel
- `mlflow_accuracy` - таблиця всіх експериментів
- `mlflow_loss` - таблиця втрат

### 5. Stat Panel
- `topk(1, mlflow_accuracy)` - найкращий експеримент
- `count(mlflow_accuracy)` - загальна кількість експериментів

## 🚀 Швидкі команди

### Перевірка доступності метрик
```bash
# Перевірка в Prometheus
curl "http://localhost:9090/api/v1/query?query=mlflow_accuracy"

# Перевірка в PushGateway
curl "http://localhost:9091/metrics"
```

### Тестування запитів
```bash
# Тест запиту в Prometheus
curl "http://localhost:9090/api/v1/query?query=avg(mlflow_accuracy)"
```

---

**Примітка**: Замініть `localhost` на відповідні адреси ваших сервісів при використанні в продакшені.
