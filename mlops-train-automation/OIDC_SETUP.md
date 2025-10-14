# OIDC Налаштування для GitLab CI

## 🔐 Налаштування OIDC аутентифікації

### ✅ Що вже зроблено:

1. **Створено OIDC Identity Provider в AWS:**
   - ARN: `arn:aws:iam::317144351228:oidc-provider/gitlab.com`
   - URL: `https://gitlab.com`

2. **Створено IAM роль для GitLab CI:**
   - Назва: `GitLab-CI-Role`
   - ARN: `arn:aws:iam::317144351228:role/GitLab-CI-Role`

3. **Налаштовано політики доступу:**
   - Step Functions: StartExecution, DescribeExecution, ListStateMachines, ListExecutions
   - Lambda: InvokeFunction, GetFunction
   - CloudWatch Logs: CreateLogGroup, CreateLogStream, PutLogEvents
   - CloudWatch Metrics: PutMetricData, GetMetricStatistics, ListMetrics

4. **Оновлено .gitlab-ci.yml:**
   - Додано OIDC токени
   - Налаштовано аутентифікацію через AWS_ROLE_ARN

### 📋 Що потрібно зробити в GitLab:

#### **Крок 1: Увійти в GitLab проект**
1. Перейти в ваш проект: `https://gitlab.com/Olekstar/mlops-train-automation`
2. Перейти в **Settings** → **CI/CD**
3. Розгорнути секцію **Variables**

#### **Крок 2: Додати змінну AWS_ROLE_ARN**
1. Натиснути **Add variable**
2. **Key**: `AWS_ROLE_ARN`
3. **Value**: `arn:aws:iam::317144351228:role/GitLab-CI-Role`
4. **Type**: Variable
5. **Environment scope**: All (default)
6. **Protect variable**: ✅ (рекомендовано)
7. **Mask variable**: ❌ (не можна маскувати ARN)
8. **Expand variable reference**: ✅
9. Натиснути **Add variable**

#### **Крок 3: Перевірити налаштування**
1. Перейти в **Settings** → **CI/CD** → **Variables**
2. Переконатися, що змінна `AWS_ROLE_ARN` присутня
3. Переконатися, що змінна `AWS_DEFAULT_REGION` присутня (us-east-1)

### 🚀 Тестування OIDC

#### **Автоматичне тестування:**
1. Зробити commit в main/develop гілку
2. GitLab CI автоматично запустить пайплайн
3. Перевірити логи job'у `train_model`

#### **Ручне тестування:**
1. Перейти в **CI/CD** → **Pipelines**
2. Натиснути **Run pipeline**
3. Вибрати гілку та натиснути **Run pipeline**

### 🔍 Перевірка роботи

#### **Успішний запуск виглядатиме так:**
```
🔐 Налаштування OIDC аутентифікації...
✅ OIDC токен налаштовано
🚀 Запуск MLOps пайплайну тренування...
📊 Параметри запуску:
   Commit: abc123
   Branch: main
   Pipeline: 12345
   Job: 67890
✅ Знайдено Step Function: arn:aws:states:us-east-1:317144351228:stateMachine:mlops-training-pipeline
🚀 Запуск Step Function...
✅ Step Function запущено:
   Execution ARN: arn:aws:states:us-east-1:317144351228:execution:mlops-training-pipeline:train-1697300000-abc123
   Execution Name: train-1697300000-abc123
```

#### **Помилки та їх рішення:**

**Помилка: "The security token included in the request is invalid"**
- Перевірити, що змінна `AWS_ROLE_ARN` правильно налаштована
- Перевірити, що OIDC Identity Provider створено

**Помилка: "User is not authorized to perform: sts:AssumeRoleWithWebIdentity"**
- Перевірити trust policy ролі `GitLab-CI-Role`
- Переконатися, що project path правильний: `Olekstar/mlops-train-automation`

**Помилка: "Step Function not found"**
- Переконатися, що інфраструктура розгорнута через `terraform apply`
- Перевірити назву Step Function: `mlops-training-pipeline`

### 📚 Корисні команди для перевірки:

```bash
# Перевірити OIDC Provider
aws iam get-open-id-connect-provider --open-id-connect-provider-arn "arn:aws:iam::317144351228:oidc-provider/gitlab.com"

# Перевірити роль
aws iam get-role --role-name GitLab-CI-Role

# Перевірити політику ролі
aws iam get-role-policy --role-name GitLab-CI-Role --policy-name GitLab-CI-Policy

# Перевірити Step Function
aws stepfunctions list-state-machines --query "stateMachines[?name=='mlops-training-pipeline']"
```

### 🔒 Безпека

- ✅ Використовується OIDC замість статичних credentials
- ✅ Роль має мінімальні необхідні дозволи
- ✅ Trust policy обмежує доступ тільки до конкретного проекту
- ✅ Змінна `AWS_ROLE_ARN` захищена в GitLab

### 🎯 Наступні кроки

1. **Додати змінну в GitLab CI** (AWS_ROLE_ARN)
2. **Протестувати пайплайн** через commit або ручний запуск
3. **Перевірити логи** в CloudWatch
4. **Моніторити виконання** Step Function в AWS Console
