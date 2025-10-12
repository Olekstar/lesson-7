#!/bin/bash

# MLOps Experiments - Quick Deployment Script
# Цей скрипт швидко розгортає всі необхідні сервіси через ArgoCD

set -e

echo "🚀 MLOps Experiments - Quick Deployment"
echo "========================================"

# Кольори для виводу
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Функція для виводу кольорового тексту
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Перевірка передумов
check_prerequisites() {
    print_status "Перевірка передумов..."
    
    # Перевірка kubectl
    if ! command -v kubectl &> /dev/null; then
        print_error "kubectl не знайдено. Будь ласка, встановіть kubectl."
        exit 1
    fi
    
    # Перевірка підключення до кластеру
    if ! kubectl cluster-info &> /dev/null; then
        print_error "Не вдається підключитися до Kubernetes кластеру."
        exit 1
    fi
    
    print_success "Передумови перевірено успішно"
}

# Створення namespace
create_namespaces() {
    print_status "Створення namespace..."
    
    # Namespace для додатків
    kubectl apply -f argocd/namespaces/monitoring.yaml
    
    print_success "Namespace створено"
}

# Розгортання сервісів
deploy_services() {
    print_status "Розгортання сервісів через ArgoCD..."
    
    # MinIO
    print_status "Розгортання MinIO..."
    kubectl apply -f argocd/applications/minio.yaml
    
    # PostgreSQL
    print_status "Розгортання PostgreSQL..."
    kubectl apply -f argocd/applications/postgres.yaml
    
    # MLflow
    print_status "Розгортання MLflow..."
    kubectl apply -f argocd/applications/mlflow.yaml
    
    # PushGateway
    print_status "Розгортання PushGateway..."
    kubectl apply -f argocd/applications/pushgateway.yaml
    
    print_success "Всі сервіси розгорнуто"
}

# Очікування готовності сервісів
wait_for_services() {
    print_status "Очікування готовності сервісів..."
    
    # Очікування MinIO
    print_status "Очікування MinIO..."
    kubectl wait --for=condition=ready pod -l app=minio -n application --timeout=300s
    
    # Очікування PostgreSQL
    print_status "Очікування PostgreSQL..."
    kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=postgresql -n application --timeout=300s
    
    # Очікування MLflow
    print_status "Очікування MLflow..."
    kubectl wait --for=condition=ready pod -l app=mlflow -n application --timeout=300s
    
    # Очікування PushGateway
    print_status "Очікування PushGateway..."
    kubectl wait --for=condition=ready pod -l app=pushgateway -n monitoring --timeout=300s
    
    print_success "Всі сервіси готові"
}

# Налаштування port-forward
setup_port_forward() {
    print_status "Налаштування port-forward..."
    
    # Створення скрипта для port-forward
    cat > start_port_forward.sh << 'EOF'
#!/bin/bash

echo "🌐 Запуск port-forward для всіх сервісів..."

# MLflow
echo "MLflow: http://localhost:5000"
kubectl port-forward svc/mlflow -n application 5000:80 &

# PushGateway
echo "PushGateway: http://localhost:9091"
kubectl port-forward svc/prometheus-pushgateway -n monitoring 9091:9091 &

# MinIO
echo "MinIO: http://localhost:9000"
kubectl port-forward svc/minio -n application 9000:9000 &

# PostgreSQL (опціонально)
echo "PostgreSQL: localhost:5432"
kubectl port-forward svc/postgresql -n application 5432:5432 &

echo "✅ Всі сервіси доступні локально"
echo "Натисніть Ctrl+C для зупинки"

wait
EOF
    
    chmod +x start_port_forward.sh
    
    print_success "Скрипт port-forward створено: ./start_port_forward.sh"
}

# Перевірка статусу
check_status() {
    print_status "Перевірка статусу сервісів..."
    
    echo ""
    echo "📊 Статус подів:"
    kubectl get pods -n application
    kubectl get pods -n monitoring
    
    echo ""
    echo "🌐 Статус сервісів:"
    kubectl get svc -n application
    kubectl get svc -n monitoring
    
    echo ""
    echo "📋 Статус ArgoCD додатків:"
    kubectl get applications -n infra-tools
}

# Головна функція
main() {
    echo "Початок розгортання MLOps Experiments..."
    echo ""
    
    check_prerequisites
    create_namespaces
    deploy_services
    wait_for_services
    setup_port_forward
    check_status
    
    echo ""
    print_success "🎉 Розгортання завершено успішно!"
    echo ""
    echo "📋 Наступні кроки:"
    echo "1. Запустіть port-forward: ./start_port_forward.sh"
    echo "2. Встановіть залежності: cd experiments && pip install -r requirements.txt"
    echo "3. Запустіть експерименти: python train_and_push.py"
    echo ""
    echo "🔗 Посилання:"
    echo "- MLflow UI: http://localhost:5000"
    echo "- PushGateway: http://localhost:9091"
    echo "- MinIO: http://localhost:9000"
    echo ""
}

# Запуск головної функції
main "$@"
