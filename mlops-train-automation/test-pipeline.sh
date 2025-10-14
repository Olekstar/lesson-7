#!/bin/bash

# Скрипт для швидкого тестування MLOps пайплайну
# Використання: ./test-pipeline.sh

set -e

echo "🚀 Тестування MLOps пайплайну..."

# Перевірка передумов
echo "🔍 Перевірка передумов..."

if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI не встановлено"
    exit 1
fi

if ! command -v terraform &> /dev/null; then
    echo "❌ Terraform не встановлено"
    exit 1
fi

echo "✅ Передумови перевірено"

# Перевірка AWS credentials
echo "🔐 Перевірка AWS credentials..."
aws sts get-caller-identity > /dev/null
echo "✅ AWS credentials налаштовано"

# Перевірка Step Function
echo "🔍 Пошук Step Function..."
STEP_FUNCTION_ARN=$(aws stepfunctions list-state-machines \
  --query "stateMachines[?name=='mlops-training-pipeline'].stateMachineArn" \
  --output text)

if [ -z "$STEP_FUNCTION_ARN" ]; then
    echo "❌ Step Function 'mlops-training-pipeline' не знайдено"
    echo "💡 Запустіть 'terraform apply' для розгортання інфраструктури"
    exit 1
fi

echo "✅ Знайдено Step Function: $STEP_FUNCTION_ARN"

# Створення тестового JSON
echo "📝 Створення тестового JSON..."
TEST_INPUT=$(cat <<EOF
{
  "source": "manual-test",
  "commit": "test-$(date +%s)",
  "branch": "test",
  "pipeline_id": "test-pipeline",
  "job_id": "test-job",
  "triggered_by": "manual-test",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF
)

echo "📊 Тестовий JSON:"
echo "$TEST_INPUT" | jq .

# Запуск Step Function
echo "🚀 Запуск Step Function..."
EXECUTION_NAME="test-$(date +%s)"
EXECUTION_ARN=$(aws stepfunctions start-execution \
  --state-machine-arn "$STEP_FUNCTION_ARN" \
  --name "$EXECUTION_NAME" \
  --input "$TEST_INPUT" \
  --query 'executionArn' \
  --output text)

echo "✅ Step Function запущено:"
echo "   Execution ARN: $EXECUTION_ARN"
echo "   Execution Name: $EXECUTION_NAME"

# Моніторинг виконання
echo "⏳ Моніторинг виконання..."
for i in {1..20}; do
    STATUS=$(aws stepfunctions describe-execution \
      --execution-arn "$EXECUTION_ARN" \
      --query 'status' \
      --output text)
    
    echo "📊 Статус ($i/20): $STATUS"
    
    if [ "$STATUS" = "SUCCEEDED" ]; then
        echo "🎉 Тест успішно завершено!"
        
        # Отримання результату
        RESULT=$(aws stepfunctions describe-execution \
          --execution-arn "$EXECUTION_ARN" \
          --query 'output' \
          --output text)
        
        echo "📈 Результат:"
        echo "$RESULT" | jq .
        break
        
    elif [ "$STATUS" = "FAILED" ] || [ "$STATUS" = "TIMED_OUT" ] || [ "$STATUS" = "ABORTED" ]; then
        echo "❌ Тест завершився з помилкою: $STATUS"
        
        ERROR=$(aws stepfunctions describe-execution \
          --execution-arn "$EXECUTION_ARN" \
          --query 'error' \
          --output text)
        
        echo "🚨 Помилка:"
        echo "$ERROR" | jq .
        exit 1
        
    else
        echo "⏳ Виконання триває... Чекаємо 15 секунд"
        sleep 15
    fi
done

if [ "$STATUS" != "SUCCEEDED" ] && [ "$STATUS" != "FAILED" ] && [ "$STATUS" != "TIMED_OUT" ] && [ "$STATUS" != "ABORTED" ]; then
    echo "⚠️ Тест не завершився за 5 хвилин. Поточний статус: $STATUS"
fi

echo "🔗 Посилання на виконання:"
echo "   https://console.aws.amazon.com/states/home?region=${AWS_DEFAULT_REGION:-us-east-1}#/executions/details/$EXECUTION_ARN"

echo "✅ Тестування завершено!"
