# Agente Lambda Completo

## 🎯 Descripción

Sistema completo de agente conversacional que integra:

- **Strands Agents SDK** con Claude 3.5 Haiku
- **Servidor MCP** para Odoo (152.123.12.34:8080)

## 🏗️ Arquitectura

```
Cliente → Agente Lambda → [MCP + Bedrock + KB] → Claude → Respuesta
```

### Componentes:

1. **Agente Lambda**: Procesa consultas usando múltiples fuentes
2. **Servidor MCP**: Datos en tiempo real de Odoo

### Códigos de respuesta:

- **200**: Éxito
- **400**: Datos inválidos
- **401**: No autorizado
- **500**: Error interno

## 📋 Estructura de Request

```json
{
  "pregunta": "Hola",
  "telefono": "5545785623",
  "guest_id": "12333",
  "client_id": "4", // # de cliente configurado en el .env del servidor MCP
  "nick_name": "Juan Perez.",
  "session_id": "12345",
  "room_id": "12345"
}
```

## 📤 Estructura de Response

```json
{
  "statusCode": 200,
  "response": "Respuesta del agente combinando todas las fuentes"
}
```

## 🚀 Deployment

### Prerrequisitos:

- AWS CLI configurado
- AWS SAM CLI instalado
- Python 3.12
- Permisos IAM adecuados
- Url de MCP con identificador para cliente (herramienta: configure_client)

### Pasos:

### Deployment manual:

```bash
# Crear paquetes
pip install -r requirements.txt -t lambda_package/
cp lambda_function.py lambda_package/
cd lambda_package && zip -r ../lambda_deployment.zip . && cd ..

cp authorizer_function.py authorizer_package/
cd authorizer_package && zip -r ../authorizer_deployment.zip . && cd ..

# Deploy con SAM
sam build
# sam deploy --guided
# con un profile específico:
sam deploy --guided
```

## 🔧 Configuración

### Variables de entorno (Lambda Principal):

- `MCP_SERVER_URL`: http://18.189.185.91:8080/mcp
- `DEFAULT_PROMPT_ARN`: ARN del prompt de Bedrock
- `MAX_RETRIES`: 5
- `RETRY_DELAY`: 15

### Servidor MCP:

- **Timeout configurable** desde botpress con la variable converse en la configuración json de botpress.

## 📈 Monitoreo

### CloudWatch Logs:

```bash
# Logs del agente
aws logs tail /aws/lambda/strands-agent-api-agent --follow

# Logs del autenticador
aws logs tail /aws/lambda/strands-agent-api-authorizer --follow
```

## 📚 Referencias

- [Strands Agents SDK](https://github.com/strands-agents/sdk-python)
- [AWS SAM Documentation](https://docs.aws.amazon.com/serverless-application-model/)
- [API Gateway Custom Authorizers](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-custom-authorizers.html)
- [Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html)

## 🤝 Soporte

Para issues o preguntas:

1. Revisar logs en CloudWatch
2. Verificar configuración de AWS
3. Consultar documentación de componentes

---

** ¡Sistema listo para producción ** 🚀
