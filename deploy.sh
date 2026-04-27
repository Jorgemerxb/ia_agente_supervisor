#!/bin/bash

# Script de deployment completo para el agente con API Gateway y autenticación

set -e

echo "=== Deployment del Agente Lambda con API Gateway y Autenticación ==="

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Función para mostrar mensajes
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Verificar dependencias
log_info "Verificando dependencias..."

if ! command -v sam &> /dev/null; then
    log_error "AWS SAM CLI no está instalado. Instálalo desde: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-cli-install.html"
    exit 1
fi

if ! command -v aws &> /dev/null; then
    log_error "AWS CLI no está instalado. Instálalo desde: https://aws.amazon.com/cli/"
    exit 1
fi

# Verificar configuración de AWS
log_info "Verificando configuración de AWS..."
if ! aws sts get-caller-identity &> /dev/null; then
    log_error "AWS CLI no está configurado correctamente. Ejecuta 'aws configure'"
    exit 1
fi

# Crear directorio temporal para el deployment
log_info "Preparando archivos para deployment..."

# Crear paquete para la función principal
log_info "Creando paquete para función principal..."
mkdir -p lambda_package
cd lambda_package

# Instalar dependencias
pip install -r ../requirements.txt -t .

# Copiar código de la función principal
cp ../lambda_function.py .

# Crear ZIP para función principal
zip -r ../lambda_deployment.zip .
cd ..
rm -rf lambda_package

log_info "Paquete principal creado: lambda_deployment.zip"

# Crear paquete para el autenticador
log_info "Creando paquete para función autenticadora..."
mkdir -p authorizer_package
cd authorizer_package

# El autenticador no necesita dependencias externas, solo código Python estándar
cp ../authorizer_function.py .

# Crear ZIP para autenticador
zip -r ../authorizer_deployment.zip .
cd ..
rm -rf authorizer_package

log_info "Paquete autenticador creado: authorizer_deployment.zip"

# Validar template SAM
log_info "Validando template SAM..."
if ! sam validate; then
    log_error "Template SAM inválido"
    exit 1
fi

# Build con SAM
log_info "Construyendo aplicación con SAM..."
sam build

# Deploy
log_info "Iniciando deployment..."

# Verificar si es el primer deployment
STACK_NAME="strands-agent-api"

if aws cloudformation describe-stacks --stack-name $STACK_NAME &> /dev/null; then
    log_info "Stack existente encontrado. Actualizando..."
    sam deploy --stack-name $STACK_NAME --capabilities CAPABILITY_IAM --no-confirm-changeset
else
    log_info "Primer deployment. Configurando..."
    sam deploy --guided --stack-name $STACK_NAME
fi

# Obtener outputs
log_info "Obteniendo información del deployment..."

API_URL=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --query 'Stacks[0].Outputs[?OutputKey==`ApiUrl`].OutputValue' --output text)
AUTHORIZER_ARN=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --query 'Stacks[0].Outputs[?OutputKey==`AuthorizerFunctionArn`].OutputValue' --output text)
AGENT_ARN=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --query 'Stacks[0].Outputs[?OutputKey==`AgentFunctionArn`].OutputValue' --output text)

# Limpiar archivos temporales
log_info "Limpiando archivos temporales..."
rm -f lambda_deployment.zip authorizer_deployment.zip

echo ""
echo "=== DEPLOYMENT COMPLETADO ==="
echo ""
log_info "API Gateway URL: $API_URL"
log_info "Función Autenticadora: $AUTHORIZER_ARN"
log_info "Función Agente: $AGENT_ARN"
echo ""
log_info "Token de autenticación: am9ycjphcyIjJHNkZjM0NTM0NTM0NQ=="
echo ""
log_info "Ejemplo de uso:"
echo "curl -X POST '$API_URL' \\"
echo "  -H 'Content-Type: application/json' \\"
echo "  -H 'Authorization: Bearer am9ycjphcyIjJHNkZjM0NTM0NTM0NQ==' \\"
echo "  -d '{\"pregunta\": \"¿Cuáles son los clientes activos?\", \"session_id\": \"test-001\"}'"
echo ""
log_info "Para monitorear logs:"
echo "aws logs tail /aws/lambda/$STACK_NAME-agent --follow"
echo "aws logs tail /aws/lambda/$STACK_NAME-authorizer --follow"
echo ""
log_info "¡Deployment completado exitosamente!"
