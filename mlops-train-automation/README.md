# MLOps Training Automation

Цей проект демонструє автоматизацію тренування ML моделей з використанням AWS Step Functions, Lambda функцій та GitLab CI/CD.

## 🏗️ Архітектура

Проект включає наступні компоненти:

- **AWS Step Function** - оркеструє пайплайн тренування
- **Lambda функції** - виконують окремі етапи (валідація даних, логування метрик)
- **Terraform** - Infrastructure as Code для розгортання AWS ресурсів
- **GitLab CI** - автоматичний запуск пайплайну при push в репозиторій

### Схема пайплайну

```
GitLab CI Push → Step Function → ValidateData → LogMetrics → CloudWatch Logs
```

## 📁 Структура проекту

```
mlops-train-automation/
├── terraform/
│   ├── main.tf                 # Основна Terraform конфігурація
│   ├── variables.tf            # Змінні та outputs
│   ├── terraform.tfstate       # Стан інфраструктури
│   ├── .terraform.lock.hcl     # Lock файл версій
│   └── lambda/
│       ├── validate.py         # Lambda функція для валідації
│       ├── log_metrics.py      # Lambda функція для логування метрик
│       ├── validate.zip        # Архів для validate функції
│       └── log_metrics.zip     # Архів для log_metrics функції
├── .gitlab-ci.yml              # GitLab CI конфігурація з OIDC
└── README.md                   # Цей файл
```

## 🚀 Швидкий старт

### Передумови

1. **AWS CLI** налаштований з відповідними credentials
2. **Terraform** версії >= 1.0
3. **GitLab** репозиторій з налаштованим CI/CD
4. **OIDC змінна** `AWS_ROLE_ARN` в GitLab CI Settings (автоматично налаштовано)

### 1. Збірка Lambda архівів

```bash
cd terraform/lambda

# Створення архівів для Lambda функцій
zip validate.zip validate.py
zip log_metrics.zip log_metrics.py

# Перевірка створених архівів
ls -la *.zip
```

**Результат:**
- `validate.zip` (938 bytes) - містить `validate.py`
- `log_metrics.zip` (1,424 bytes) - містить `log_metrics.py`

**Важливо:** Архіви повинні містити тільки Python файли без директорій!

### 2. Розгортання інфраструктури через Terraform

```bash
cd terraform

# Ініціалізація Terraform
terraform init

# Планування розгортання
terraform plan

# Розгортання інфраструктури
terraform apply

# Перевірка створених ресурсів
terraform output
```

**Що створюється:**
- ✅ **2 Lambda функції**: `mlops-validate-data`, `mlops-log-metrics`
- ✅ **2 IAM ролі**: `mlops-lambda-role`, `mlops-step-function-role`
- ✅ **1 Step Function**: `mlops-training-pipeline`
- ✅ **1 CloudWatch Log Group**: `/aws/stepfunctions/mlops-training-pipeline`

**Важливо:** Переконайтеся, що AWS CLI налаштований з правильними credentials!

### 3. Налаштування GitLab CI

#### 🔐 OIDC налаштування (рекомендовано):

**OIDC вже налаштовано автоматично!** Використовується безпечна аутентифікація через AWS IAM ролі.

**Необхідна змінна в GitLab CI Settings:**
- `AWS_ROLE_ARN` = `arn:aws:iam::317144351228:role/GitLab-CI-Role`

**Як додати змінну:**
1. Перейти в GitLab: **Settings** → **CI/CD** → **Variables**
2. Натиснути **Add variable**
3. **Key**: `AWS_ROLE_ARN`
4. **Value**: `arn:aws:iam::317144351228:role/GitLab-CI-Role`
5. **Protect variable**: ✅
6. **Expand variable reference**: ✅

**Детальна документація:** Дивіться файл `OIDC_SETUP.md` для повних інструкцій.

#### 📋 Як працює GitLab CI:

**Етапи пайплайну:**
1. **deploy** - Розгортання інфраструктури (ручний запуск)
2. **train** - Запуск тренування моделі (автоматичний при push)

**Job: train_model**
- **Тригери**: Push в main/develop гілки, Merge requests, Ручний запуск
- **Процес**: Отримання ARN → Створення JSON → Запуск Step Function → Моніторинг
- **Аутентифікація**: OIDC токени через AWS_ROLE_ARN

#### 🔄 Альтернативний спосіб (старий):

Якщо потрібно використовувати статичні credentials:
- `AWS_ACCESS_KEY_ID` - AWS Access Key
- `AWS_SECRET_ACCESS_KEY` - AWS Secret Key
- `AWS_DEFAULT_REGION` - AWS регіон (us-east-1)

### 4. Ручний запуск Step Function

```bash
# Отримання ARN Step Function
STEP_FUNCTION_ARN=$(aws stepfunctions list-state-machines \
  --query "stateMachines[?name=='mlops-training-pipeline'].stateMachineArn" \
  --output text)

# Створення JSON з параметрами
INPUT_JSON='{
  "source": "manual",
  "commit": "manual-test",
  "branch": "main",
  "pipeline_id": "manual",
  "job_id": "manual",
  "triggered_by": "manual",
  "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'"
}'

# Запуск Step Function
aws stepfunctions start-execution \
  --state-machine-arn "$STEP_FUNCTION_ARN" \
  --name "manual-test-$(date +%s)" \
  --input "$INPUT_JSON"
```

## 📋 Приклади JSON параметрів

### 🔧 Ручний запуск:
```json
{
  "source": "manual",
  "commit": "manual-test",
  "branch": "main",
  "pipeline_id": "manual",
  "job_id": "manual",
  "triggered_by": "manual",
  "timestamp": "2024-10-14T17:30:00Z"
}
```

### 🚀 GitLab CI запуск:
```json
{
  "source": "gitlab-ci",
  "commit": "abc123def456",
  "branch": "main",
  "pipeline_id": "12345678",
  "job_id": "87654321",
  "triggered_by": "gitlab-ci",
  "timestamp": "2024-10-14T17:30:00Z"
}
```

### 📊 Структура параметрів:
- **source**: Джерело запуску (`manual`, `gitlab-ci`)
- **commit**: SHA коміту Git
- **branch**: Назва гілки
- **pipeline_id**: ID пайплайну GitLab
- **job_id**: ID job'у GitLab
- **triggered_by**: Хто запустив (`manual`, `gitlab-ci`)
- **timestamp**: Час запуску в ISO форматі

## 🔧 Детальний опис компонентів

### Lambda функції

#### validate.py
- **Призначення**: Валідація даних перед тренуванням
- **Вхідні параметри**: JSON з метаданими про commit, branch, timestamp
- **Вихідні дані**: Результати валідації та статус готовності до тренування
- **Логіка**: Симуляція перевірки якості даних, кількості зразків, відсутніх значень

#### log_metrics.py
- **Призначення**: Логування метрик після тренування
- **Вхідні параметри**: Результати валідації з попереднього кроку
- **Вихідні дані**: Метрики тренування та статус завершення
- **Логіка**: Симуляція обчислення метрик моделі та збереження в CloudWatch

### Step Function

**Структура пайплайну**:
1. **ValidateData** → Lambda функція валідації
2. **LogMetrics** → Lambda функція логування метрик
3. **Error Handling** → Обробка помилок на кожному етапі

**Особливості**:
- Retry логіка для Lambda функцій
- Error handling з детальними повідомленнями
- CloudWatch Logs для моніторингу

### Terraform конфігурація

#### IAM ролі та політики
- **Lambda роль**: Дозволи на CloudWatch Logs та метрики
- **Step Function роль**: Дозволи на виклик Lambda функцій
- **Мінімальні дозволи**: Принцип найменших привілеїв

#### Lambda функції
- **Runtime**: Python 3.9
- **Timeout**: 30 секунд
- **Environment variables**: Налаштування середовища
- **Tags**: Метадані для управління ресурсами

#### Step Function
- **State Machine**: JSON-схема з двома станами
- **Error Handling**: Catch блоки для обробки помилок
- **Retry Logic**: Автоматичні повторні спроби

## 📊 GitLab CI робота

### Етапи пайплайну

1. **deploy** - Розгортання інфраструктури (ручний запуск)
2. **train** - Запуск тренування моделі (автоматичний при push)

### Job: train_model

**Тригери**:
- Push в main/develop гілки
- Merge requests
- Ручний запуск

**Процес виконання**:
1. Отримання ARN Step Function
2. Створення унікальної назви виконання
3. Формування JSON з параметрами
4. Запуск Step Function
5. Моніторинг статусу виконання
6. Відображення результатів

**JSON параметри**:
```json
{
  "source": "gitlab-ci",
  "commit": "abc123",
  "branch": "main",
  "pipeline_id": "12345",
  "job_id": "67890",
  "triggered_by": "gitlab-ci",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## 🔍 Перевірка роботи системи

### 1. Перевірка Lambda функцій

```bash
# Список Lambda функцій
aws lambda list-functions --query 'Functions[?contains(FunctionName, `mlops`)].{Name:FunctionName,Runtime:Runtime,LastModified:LastModified}'

# Тестування Lambda функції
aws lambda invoke \
  --function-name mlops-validate-data \
  --payload '{"source":"test","commit":"test123"}' \
  response.json

cat response.json | jq .
```

### 2. Перевірка Step Function

```bash
# Список State Machines
aws stepfunctions list-state-machines

# Останні виконання
aws stepfunctions list-executions \
  --state-machine-arn $(aws stepfunctions list-state-machines --query "stateMachines[?name=='mlops-training-pipeline'].stateMachineArn" --output text) \
  --max-items 5
```

### 3. Перевірка CloudWatch Logs

```bash
# Логи Lambda функцій
aws logs describe-log-groups --log-group-name-prefix "/aws/lambda/mlops"

# Логи Step Function
aws logs describe-log-groups --log-group-name-prefix "/aws/stepfunctions"
```

## 🛠️ Усунення неполадок

### Проблема: Lambda функція не запускається

**Рішення**:
1. Перевірте IAM ролі та дозволи
2. Перевірте timeout налаштування
3. Перевірте логи в CloudWatch

```bash
aws logs tail /aws/lambda/mlops-validate-data --follow
```

### Проблема: Step Function не знаходить Lambda функції

**Рішення**:
1. Перевірте ARN Lambda функцій в Terraform
2. Перевірте IAM дозволи Step Function ролі
3. Перевірте назви функцій

### Проблема: GitLab CI не може запустити Step Function

**Рішення**:
1. Перевірте AWS credentials в GitLab CI
2. Перевірте регіон AWS
3. Перевірте дозволи для Step Functions

```bash
# Тест AWS CLI в GitLab CI
aws sts get-caller-identity
```

## 📈 Розширення функціональності

### Додавання нових етапів

1. Створіть нову Lambda функцію
2. Додайте архів в `terraform/lambda/`
3. Оновіть `main.tf` з новою функцією
4. Додайте стан в Step Function definition

### Інтеграція з MLflow

```python
# Приклад інтеграції з MLflow
import mlflow

def lambda_handler(event, context):
    mlflow.set_tracking_uri("http://mlflow-server:5000")
    
    with mlflow.start_run():
        mlflow.log_param("learning_rate", 0.01)
        mlflow.log_metric("accuracy", 0.95)
        mlflow.log_model(model, "model")
```

### Додавання моніторингу

```python
# CloudWatch метрики
import boto3

cloudwatch = boto3.client('cloudwatch')
cloudwatch.put_metric_data(
    Namespace='MLOps/Training',
    MetricData=[
        {
            'MetricName': 'ModelAccuracy',
            'Value': accuracy,
            'Unit': 'None'
        }
    ]
)
```

## 🔐 Безпека

### IAM дозволи
- Мінімальні необхідні дозволи
- Окрема роль для кожної Lambda функції
- Обмеження доступу до ресурсів

### Secrets Management
```python
# Використання AWS Secrets Manager
import boto3

secrets_client = boto3.client('secretsmanager')
secret = secrets_client.get_secret_value(SecretId='mlops/api-key')
api_key = secret['SecretString']
```

## 📚 Корисні посилання

- [AWS Step Functions Documentation](https://docs.aws.amazon.com/step-functions/)
- [AWS Lambda Documentation](https://docs.aws.amazon.com/lambda/)
- [Terraform AWS Provider](https://registry.terraform.io/providers/hashicorp/aws/latest/docs)
- [GitLab CI/CD Documentation](https://docs.gitlab.com/ee/ci/)
- [AWS IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)

## 🎯 Наступні кроки

1. **Додайте реальне тренування моделей** замість симуляції
2. **Інтегруйте з MLflow** для трекінгу експериментів
3. **Додайте алерти** в CloudWatch для критичних помилок
4. **Реалізуйте A/B тестування** різних версій моделей
5. **Додайте автоматичне тестування** моделей перед деплоєм
6. **Налаштуйте моніторинг** продуктивності моделей в продакшені

## 🔍 Перевірка Step Function через AWS Console

### Доступ до AWS Console

1. **Відкрийте AWS Console**: https://console.aws.amazon.com/
2. **Перейдіть до Step Functions**: https://console.aws.amazon.com/states/
3. **Знайдіть State Machine**: `mlops-training-pipeline`
4. **Перегляньте виконання**: Натисніть на State Machine → Executions

### Перевірка виконань

- **Статус**: SUCCEEDED, FAILED, RUNNING
- **Деталі**: Натисніть на конкретне виконання
- **Логи**: Перегляньте логи Lambda функцій
- **Метрики**: CloudWatch метрики та логи

## 📊 Приклад JSON через GitLab CI

### GitLab CI автоматично передає:

```json
{
  "source": "gitlab-ci",
  "commit": "abc123def456",
  "branch": "main",
  "pipeline_id": "12345678",
  "job_id": "87654321",
  "triggered_by": "gitlab-ci",
  "timestamp": "2024-10-14T17:30:00Z"
}
```

### Ручний запуск:

```json
{
  "source": "manual",
  "commit": "manual-test",
  "branch": "main",
  "pipeline_id": "manual",
  "job_id": "manual",
  "triggered_by": "manual",
  "timestamp": "2024-10-14T17:30:00Z"
}
```

## 📞 Підтримка

При виникненні проблем:
1. Перевірте логи в CloudWatch
2. Перевірте статус виконань в Step Functions Console
3. Перевірте IAM дозволи
4. Створіть issue в репозиторії з детальним описом проблеми
