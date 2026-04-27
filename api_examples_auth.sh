#!/bin/bash

# Ejemplos de invocación del API con autenticación Bearer
# Reemplaza YOUR_API_URL con la URL real de tu API Gateway

API_URL="https://your-api-id.execute-api.us-east-2.amazonaws.com/Prod/chat"
BEARER_TOKEN="am9ycjphcyIjJHNkZjM0NTM0NTM0NQ=="

echo "=== Ejemplos del Agente Lambda con Autenticación Bearer ==="
echo "API URL: $API_URL"
echo "Bearer Token: $BEARER_TOKEN"
echo ""

# Función para hacer requests con autenticación
make_authenticated_request() {
    local data="$1"
    local description="$2"
    
    echo -e "\n=== $description ==="
    echo "Request data: $data"
    echo "Response:"
    
    curl -X POST "$API_URL" \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer $BEARER_TOKEN" \
        -d "$data" \
        -w "\nHTTP Status: %{http_code}\nTime: %{time_total}s\n" \
        -s | jq '.' 2>/dev/null || echo "Response received (not JSON formatted)"
    
    echo "---"
}

# Ejemplo 1: Consulta básica
make_authenticated_request '{
    "pregunta": "¿Cuáles son los clientes activos en Odoo?",
    "session_id": "auth-session-001"
}' "Consulta básica de clientes"

# Ejemplo 2: Consulta con Knowledge Base
make_authenticated_request '{
    "pregunta": "¿Cómo configurar un nuevo módulo en Odoo paso a paso?",
    "session_id": "auth-session-002",
    "prompt_variables": {
        "tipo_consulta": "configuracion",
        "nivel_detalle": "paso_a_paso"
    }
}' "Consulta de configuración con Knowledge Base"

# Ejemplo 3: Consulta mixta
make_authenticated_request '{
    "pregunta": "Muéstrame los productos con stock bajo y explícame cómo configurar alertas",
    "session_id": "auth-session-003",
    "prompt_variables": {
        "umbral_stock": "10",
        "incluir_configuracion": "true"
    }
}' "Consulta mixta (datos + documentación)"

# Ejemplo 4: Análisis con variables personalizadas
make_authenticated_request '{
    "pregunta": "Dame un reporte de ventas y mejores prácticas",
    "session_id": "auth-session-004",
    "prompt_variables": {
        "periodo": "ultimo_mes",
        "incluir_mejores_practicas": "true",
        "formato": "detallado"
    }
}' "Análisis con mejores prácticas"

echo -e "\n=== Pruebas de autenticación ==="

# Ejemplo 5: Sin token (debe fallar)
echo -e "\n=== Prueba sin token (debe fallar con 401) ==="
curl -X POST "$API_URL" \
    -H "Content-Type: application/json" \
    -d '{"pregunta": "Test sin auth", "session_id": "no-auth"}' \
    -w "\nHTTP Status: %{http_code}\n" \
    -s

# Ejemplo 6: Token inválido (debe fallar)
echo -e "\n=== Prueba con token inválido (debe fallar con 401) ==="
curl -X POST "$API_URL" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer invalid_token_here" \
    -d '{"pregunta": "Test con token inválido", "session_id": "invalid-auth"}' \
    -w "\nHTTP Status: %{http_code}\n" \
    -s

# Ejemplo 7: Formato de token incorrecto (debe fallar)
echo -e "\n=== Prueba con formato incorrecto (debe fallar con 401) ==="
curl -X POST "$API_URL" \
    -H "Content-Type: application/json" \
    -H "Authorization: $BEARER_TOKEN" \
    -d '{"pregunta": "Test sin Bearer prefix", "session_id": "wrong-format"}' \
    -w "\nHTTP Status: %{http_code}\n" \
    -s

echo -e "\n=== Pruebas de validación de datos ==="

# Ejemplo 8: Sin pregunta (debe fallar con 400)
make_authenticated_request '{
    "session_id": "validation-test-001"
}' "Prueba sin pregunta (debe fallar con 400)"

# Ejemplo 9: Sin session_id (debe fallar con 400)
make_authenticated_request '{
    "pregunta": "Test sin session_id"
}' "Prueba sin session_id (debe fallar con 400)"

echo -e "\n=== Información de monitoreo ==="
echo ""
echo "Para monitorear los logs en tiempo real:"
echo "aws logs tail /aws/lambda/strands-agent-api-authorizer --follow"
echo "aws logs tail /aws/lambda/strands-agent-api-agent --follow"
echo ""
echo "Para ver métricas en CloudWatch:"
echo "- Busca 'strands-agent-api' en CloudWatch Metrics"
echo "- Revisa Lambda > Functions > Duration, Errors, Invocations"
echo "- Revisa API Gateway > APIs > 4XXError, 5XXError, Count, Latency"
echo ""
echo "Códigos de respuesta esperados:"
echo "- 200: Éxito"
echo "- 400: Datos inválidos (falta pregunta o session_id)"
echo "- 401: No autorizado (token inválido o faltante)"
echo "- 500: Error interno del servidor"
echo ""
echo "=== Fin de ejemplos ==="
