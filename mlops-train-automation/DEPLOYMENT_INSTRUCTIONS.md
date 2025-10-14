# Інструкції для завантаження домашнього завдання

## ✅ Перевірка виконання всіх вимог

### 1. Step Function створено через Terraform ✅
- ✅ Мінімум два кроки: ValidateData → LogMetrics
- ✅ Правильна структура з error handling та retry логікою
- ✅ CloudWatch Logs для моніторингу

### 2. Lambda функції зберігаються у terraform/lambda/ ✅
- ✅ validate.py та log_metrics.py
- ✅ validate.zip та log_metrics.zip архіви
- ✅ Підключені до ресурсу aws_lambda_function

### 3. У main.tf створено ✅
- ✅ IAM ролі для Lambda і Step Function
- ✅ Lambda функції з правильними налаштуваннями
- ✅ Step Function з правильною структурою

### 4. GitLab CI (.gitlab-ci.yml) містить ✅
- ✅ Етап train-model з aws stepfunctions start-execution
- ✅ Використання офіційного образу AWS CLI
- ✅ Передачу параметрів через -input
- ✅ Моніторинг статусу виконання

### 5. README.md містить ✅
- ✅ Як зібрати архіви .zip
- ✅ Як запустити terraform apply
- ✅ Як вручну перевірити Step Function через AWS Console
- ✅ Як працює GitLab CI job
- ✅ Приклад переданого JSON через CI

## 📁 Структура проекту

```
mlops-train-automation/
├── terraform/
│   ├── main.tf                 # Terraform конфігурація
│   ├── variables.tf            # Змінні та outputs
│   └── lambda/
│       ├── validate.py         # Lambda функція валідації
│       ├── log_metrics.py     # Lambda функція логування
│       ├── validate.zip       # Архів validate функції
│       └── log_metrics.zip    # Архів log_metrics функції
├── .gitlab-ci.yml              # GitLab CI конфігурація
├── README.md                   # Детальна документація
├── example-input.json          # Приклад JSON параметрів
└── test-pipeline.sh           # Скрипт для тестування
```

## 🚀 Наступні кроки

### 1. Створення гілки lesson-10
```bash
git checkout -b lesson-10
git add .
git commit -m "ДЗ10: MLOps Training Automation з Step Functions"
git push origin lesson-10
```

### 2. Завантаження в LMS
1. Створіть .zip архів проекту
2. Назвіть файл: `ДЗ10_Starovit_Oleksandr.zip`
3. Завантажте в LMS
4. Додайте посилання на гілку lesson-10

### 3. Тестування (опціонально)
```bash
# Розгортання інфраструктури
cd terraform
terraform init
terraform apply

# Тестування пайплайну
cd ..
./test-pipeline.sh
```

## 🔗 Корисні посилання

- **AWS Step Functions Console**: https://console.aws.amazon.com/states/
- **AWS Lambda Console**: https://console.aws.amazon.com/lambda/
- **CloudWatch Logs**: https://console.aws.amazon.com/cloudwatch/home#logsV2:
- **GitLab CI Documentation**: https://docs.gitlab.com/ee/ci/

## 📊 Очікувані результати

Після розгортання в AWS будуть створені:
- 2 Lambda функції (mlops-validate-data, mlops-log-metrics)
- 1 Step Function (mlops-training-pipeline)
- 2 IAM ролі з відповідними дозволами
- CloudWatch Log Groups для моніторингу

GitLab CI буде автоматично запускати Step Function при push в репозиторій.
