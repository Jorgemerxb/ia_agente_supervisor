import json
import os
import boto3
import time
import asyncio
import hmac
from strands import Agent,tool
from time_parser import get_temporal_context
from botocore.exceptions import ClientError
from strands.tools.mcp import MCPClient
from strands_tools import calculator, current_time
from mcp.client.streamable_http import streamablehttp_client
from strands.session.s3_session_manager import S3SessionManager
from datetime import datetime, timedelta
from pprint import pprint
import locale

DEFAULT_RESPONSE = "Hola, mi nombre es Sophia. No se como apoyarte con eso.\nCon gusto te conecto con un asesor.[IA_TRANSFER_TRIGGER]"

s3_bucket_sessions = os.environ.get('S3_BUCKET_NAME', 'agent-sessions')
AUTH_TOKEN = os.environ.get('AUTH_TOKEN', '')

def _validar_token(event: dict) -> bool:
    """Valida el Bearer token del header Authorization."""
    headers = event.get('headers') or {}
    auth_header = headers.get('authorization') or headers.get('Authorization') or ''
    expected = f"Bearer {AUTH_TOKEN}"
    # compare_digest evita timing attacks
    return hmac.compare_digest(auth_header.strip(), expected)

def lambda_handler(event, context):
    """
    Función Lambda que procesa preguntas usando Claude 3.5 Haiku
    con conexión a servidor MCP de Odoo, Prompt de Bedrock y Knowledge Base
    """

    # --- Autorización por Bearer token ---
    if AUTH_TOKEN and not _validar_token(event):
        return {
            'statusCode': 401,
            'body': json.dumps({'error': 'No autorizado. Header requerido: Authorization: Bearer <token>'})
        }

    try:
        # Obtener parámetros del evento
        body = json.loads(event['body'])
        pregunta = body.get('pregunta')
        telefono = body.get('telefono','')
        guest_id = body.get('guest_id','')
        client_id = body.get('client_id','')
        nick_name = body.get('nick_name','')
        extra_prompt = body.get('extra_prompt','')
        mail = body.get('mail','')
        company_phone = body.get('company_phone','')
        session_id = body.get('session_id')
        room_id = body.get('room_id')
        prompt_arn = body.get('prompt_arn', 'arn:aws:bedrock:us-east-2:258493626704:prompt/5JY5PQBP5B')
        prompt_variables = body.get('prompt_variables', {})
        extras = {
            'telefono': telefono,
            'guest_id': guest_id,
            'client_id': client_id,
            'nick_name': nick_name,
            'extra_prompt': extra_prompt,
            'mail': mail,
            'company_phone': company_phone,
            'room_id': room_id
        }
        print(f"session_id: {session_id}")
        print(f"extras: {extras}")
        if not pregunta:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'La variable "pregunta" es requerida'})
            }
        
        if not session_id:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'La variable "session_id" es requerida'})
            }
        
        # Ejecutar la lógica asíncrona
        print(f"Pregunta: {pregunta}")
        respuesta = asyncio.run(procesar_pregunta(pregunta, session_id, prompt_arn, prompt_variables, extras))
        
        return {
            'statusCode': 200,
            'body': json.dumps({'response': respuesta})
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': f'Error interno: {str(e)}'})
        }

async def procesar_pregunta(pregunta, session_id, prompt_arn, prompt_variables, extras):
    if(extras.get('room_id')):
        send_task_to_conversational_agent(
            customer_inquiry=pregunta,
            client_id=extras.get('client_id'),
            customer_name=extras.get('nick_name'),
            priority="medium",
            context="",
            function=os.getenv('FUNCTION_NAME'),
            room_id=extras.get('room_id')
        )
        return ""
        
        
    """
    Procesa la pregunta usando el agente con Claude, MCP, Prompt de Bedrock y Knowledge Base
    https://strandsagents.com/latest/documentation/docs/user-guide/concepts/tools/mcp-tools/#2-streamable-http
    """
    try:
 
        mcp_server_url = os.environ['MCP_SERVER_URL']
        print(f"MCP SERVER: ----  {mcp_server_url}")
        mcp_server = MCPClient(lambda: streamablehttp_client(mcp_server_url))
        
        fecha_actual = datetime.now()

        # Restar 6 horas usando timedelta
        fecha_menos_6_horas = fecha_actual - timedelta(hours=6)
        # Formatear la fecha restada en el formato deseado
        fecha_a = fecha_menos_6_horas.strftime('%A, mes: %b dia: %d año:%Y %H:%M:%S')      
        
        print(f"Fecha actual ----------> : {fecha_a}")
        SYSTEM_PROMPT = f"""

        FECHAS:
        1. La fecha actual es {fecha_a} de la ciudad de México (UTC-6), está en ingles, traducela a español y usala para referencias en tus calculos que te pidan.
        2. Si solo se menciona un día de la semana se refieren al siguiente día que corresponda en el futuro.
        3. Todas las preguntas sobre fecha y hora son en la zona horaria de Ciudad de México, la respuesta ya está en horario de México, no tienes que convertir la hora.
        
        USUARIO:
        El room_id es: {extras['room_id']}.
        Su telefono es: {extras['telefono']}, Su identificador guest_id es: {extras['guest_id']}, su nombre de whatsapp es: {extras['nick_name']} que no necesariamente es su nombre real.
        su correo es: {extras['mail']}.
        El telefono del cual viene es: {extras['company_phone']}.

        {extras['extra_prompt']}

        Este es tu contexto:
        """
        print(f"SYSTEM_PROMPT")
        response = ""
        with mcp_server:
            cliente_id = extras['client_id']
            setear_id_cliente = mcp_server.call_tool_sync(
                name='configure_client',
                arguments={'client_id': cliente_id},
                tool_use_id='2'
            )
            print(f"setear_id_cliente: {setear_id_cliente}")
            prompt_agente = mcp_server.call_tool_sync(name='get_user_prompt', tool_use_id='2')
            pre_prompt = prompt_agente['content'][0]['text']
            prompt_data = json.loads(pre_prompt)
            prompt_del_agente = ""
            if prompt_agente:
                prompt_del_agente = prompt_data.get('prompt', '')
                print(f"prompt_del_agente: {prompt_del_agente}")
                SYSTEM_PROMPT += prompt_del_agente + "\n" # Agregar el prompt del agente que tienen en odoo.
                # print(f"Resultado configuración MCP: {resultado}")
            print(f"prompt_del_agente: {prompt_del_agente}")
            preguntas = mcp_server.call_tool_sync(
                    name='preguntas_contacto',
                    arguments={'phone': extras['telefono']},
                    tool_use_id='2'
            )
            # Parsear el texto JSON
            content = preguntas.get('content', [])
            if not content:
                print("Sin contenido en la respuesta")
            else:
                resultado = json.loads(content[0]['text'])  # convierte string → dict
                if not resultado.get('success', False):
                    # success es false
                    print(f"No hay contacto.")
                else:
                    # success es true, procede normal
                    preguntas_por_responder = resultado
                    print(f"preguntas_por_responder ------------ : {preguntas_por_responder}")
                    SYSTEM_PROMPT += f"\Preguntas por responder del cliente : {preguntas_por_responder} preguntas por responder, pregúntalas de manera discreta luego de saludar y luego que el cliente ya haya interacturado un poco contigo pero sin insistir demasiado, usa el question_id (que es la columna 4 del csv) para que respondas a cada pregunta usando la herramienta: guarda_respuesta, fijate tambien en el tipo de dato mediante question_data_type y adaptalo para poder guardarlo de manera correcta, compara las respuestas del usuario con la lista de preguntas y de ser necesario guarda en secuencia cada pregunta que haya respondido.\n"
            
            herramientas_mcp = mcp_server.list_tools_sync()
            # for herramienta in herramientas_mcp:
            #     print("Herramienta:", herramienta.name)
            os.environ['region'] = 'us-east-2'
            os.environ['AWS_DEFAULT_REGION'] = os.environ['region']
            os.environ['AWS_REGION'] = os.environ['region']
            session_man = S3SessionManager(
                session_id=session_id,
                bucket = s3_bucket_sessions, # Bucket existente en us-east-2  = agent-sessions-general
                prefix="demo/",  # Optional prefijo
                #boto_session=boto_session,  # Optional boto3 session
                region_name = os.environ['AWS_REGION']  # Optional AWS region (if boto_session not provided)
            )
            agent = Agent(
                system_prompt = SYSTEM_PROMPT,
                #model="anthropic.claude-3-5-sonnet-20241022-v2:0", #modelo base
                model="us.anthropic.claude-sonnet-4-20250514-v1:0",  # Inference profile
                # session_id=session_id,
                tools=[herramientas_mcp],
                session_manager=session_man
            )
            #******************** Reintentos  ********************
            MAX_RETRIES = 3
            RETRY_DELAY = 5   # segundos base, se duplica en cada intento (backoff exponencial)
            RETRYABLE_ERRORS = (
                "throttling",
                "throttled",
                "rate exceeded",
                "too many requests",
                "serviceunavailable",
                "connection",
                "timeout",
                "read timeout",
            )

            for attempt in range(1, MAX_RETRIES + 1):
                try:
                    print(f"Intento {attempt}/{MAX_RETRIES} -- llamando al agente...")
                    response = agent(pregunta)
                    print(f"Intento {attempt} exitoso.")
                    break  # exito -> salir del loop
                except Exception as e:
                    error_msg = str(e).lower()
                    es_reintentable = any(kw in error_msg for kw in RETRYABLE_ERRORS)
                    print(f"Intento {attempt}/{MAX_RETRIES} fallido: {str(e)}")

                    if not es_reintentable:
                        # Error definitivo, no tiene caso reintentar
                        print(f"Error no reintentable en intento {attempt}. Retornando respuesta por defecto.")
                        return json.dumps(DEFAULT_RESPONSE)

                    if attempt < MAX_RETRIES:
                        wait = RETRY_DELAY * (2 ** (attempt - 1))   # 10s -> 20s -> 30s
                        print(f"Reintentando en {wait}s...")
                        await asyncio.sleep(wait)
                    else:
                        # Ultimo intento agotado -> retornar respuesta por defecto
                        print(f"Todos los intentos fallaron. Retornando respuesta por defecto.")
                        return json.dumps(DEFAULT_RESPONSE)
            
            texto = extraer_texto_respuesta(response)
            return json.dumps(texto)

    except Exception as e:
        raise Exception(f"Error procesando la pregunta :: {str(e)}")


def extraer_texto_respuesta(response):

    """Extrae el texto de la respuesta del agente de manera robusta"""
    
    DEFAULT = "Hola, mi nombre es Sophia 😊 No sé cómo apoyarte con eso.\nCon gusto te conecto con un asesor.[IA_TRANSFER_TRIGGER]"
    
    try:
        message = response.message
        if not message:
            print("⚠️ response.message está vacío")
            return DEFAULT
        
        content = message.get('content', [])
        stop_reason = getattr(response, 'stop_reason', None)
        
        print(f"stop_reason: {stop_reason}")
        print(f"content blocks: {len(content)}")
        
        # Buscar el primer bloque de texto en el content
        for block in content:
            if 'text' in block and block['text'].strip():
                return block['text']
        
        # Si llegamos aquí, no hay texto — puede ser tool_use sin texto previo
        # Strands debería haber resuelto el ciclo, pero si no:
        if stop_reason == 'tool_use':
            print("⚠️ stop_reason es tool_use — el ciclo no se completó")
            return DEFAULT
        
        print(f"⚠️ No se encontró texto. Content completo: {content}")
        return DEFAULT

    except Exception as e:
        print(f"❌ Error extrayendo respuesta: {str(e)}")
        return DEFAULT


def send_task_to_conversational_agent(
    customer_inquiry: str,
    client_id: str,
    customer_name: str = "",
    priority: str = "medium",
    context: str = "",
    function: str = "",
    room_id: str = ""
) -> str:
    lambda_client = boto3.client('lambda', region_name='us-east-1')
    payload = {
        "customer_inquiry": customer_inquiry,
        "customer_name": customer_name,
        "priority": priority,
        "context": context,
        "client_id": client_id,
        "room_id": room_id
    }
    
    response = lambda_client.invoke(
        FunctionName=function,
        InvocationType="RequestResponse",   # síncrono (espera la respuesta)
        Payload=json.dumps(payload)
    )
    
    result = json.loads(response["Payload"].read())
    return result.get("result", str(result))