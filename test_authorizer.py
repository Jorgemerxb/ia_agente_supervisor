#!/usr/bin/env python3
"""
Script para probar la función autenticadora localmente
"""

import json
import sys
import os

# Agregar el directorio actual al path para importar la función
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from authorizer_function import lambda_handler, validate_token, extract_token_from_event

def test_token_validation():
    """
    Prueba la validación de tokens
    """
    print("=== Pruebas de validación de tokens ===")
    
    # Token válido
    valid_token = "WQFUQ448f19tPyF8QiR5pdbyOTsrg4mXyZBprUZYq28vFEG1ZFXUhThOBUwhGeWvLucUhXrZ2ToI0lWc9mpVDvJgfZ7PrJ2wqsXwDxhdoyLoHISU"
    result = validate_token(valid_token)
    print(f"Token válido: {result} (esperado: True)")
    
    # Token inválido
    invalid_token = "invalid_token_here"
    result = validate_token(invalid_token)
    print(f"Token inválido: {result} (esperado: False)")
    
    # Token vacío
    empty_token = ""
    result = validate_token(empty_token)
    print(f"Token vacío: {result} (esperado: False)")

def test_token_extraction():
    """
    Prueba la extracción de tokens del evento
    """
    print("\n=== Pruebas de extracción de tokens ===")
    
    # Evento con token válido
    event_valid = {
        'headers': {
            'Authorization': 'Bearer am9ycjphcyIjJHNkZjM0NTM0NTM0NQ=='
        }
    }
    
    try:
        token = extract_token_from_event(event_valid)
        print(f"Token extraído correctamente: {token}")
    except Exception as e:
        print(f"Error extrayendo token válido: {e}")
    
    # Evento sin header Authorization
    event_no_auth = {
        'headers': {
            'Content-Type': 'application/json'
        }
    }
    
    try:
        token = extract_token_from_event(event_no_auth)
        print(f"Token extraído (no debería): {token}")
    except Exception as e:
        print(f"Error esperado sin Authorization: {e}")
    
    # Evento con formato incorrecto
    event_wrong_format = {
        'headers': {
            'Authorization': 'am9ycjphcyIjJHNkZjM0NTM0NTM0NQ=='  # Sin 'Bearer '
        }
    }
    
    try:
        token = extract_token_from_event(event_wrong_format)
        print(f"Token extraído (formato incorrecto): {token}")
    except Exception as e:
        print(f"Error esperado formato incorrecto: {e}")

def test_full_authorizer():
    """
    Prueba completa del autenticador
    """
    print("\n=== Pruebas completas del autenticador ===")
    
    # Evento válido
    valid_event = {
        'type': 'TOKEN',
        'methodArn': 'arn:aws:execute-api:us-east-2:123456789012:abcdef123/test/POST/chat',
        'headers': {
            'Authorization': 'Bearer am9ycjphcyIjJHNkZjM0NTM0NTM0NQ=='
        }
    }
    
    print("Prueba con token válido:")
    result = lambda_handler(valid_event, None)
    print(json.dumps(result, indent=2))
    print(f"Efecto: {result['policyDocument']['Statement'][0]['Effect']} (esperado: Allow)")
    
    # Evento inválido
    invalid_event = {
        'type': 'TOKEN',
        'methodArn': 'arn:aws:execute-api:us-east-2:123456789012:abcdef123/test/POST/chat',
        'headers': {
            'Authorization': 'Bearer invalid_token'
        }
    }
    
    print("\nPrueba con token inválido:")
    result = lambda_handler(invalid_event, None)
    print(json.dumps(result, indent=2))
    print(f"Efecto: {result['policyDocument']['Statement'][0]['Effect']} (esperado: Deny)")
    
    # Evento sin Authorization
    no_auth_event = {
        'type': 'TOKEN',
        'methodArn': 'arn:aws:execute-api:us-east-2:123456789012:abcdef123/test/POST/chat',
        'headers': {
            'Content-Type': 'application/json'
        }
    }
    
    print("\nPrueba sin header Authorization:")
    result = lambda_handler(no_auth_event, None)
    print(json.dumps(result, indent=2))
    print(f"Efecto: {result['policyDocument']['Statement'][0]['Effect']} (esperado: Deny)")

def test_case_insensitive_headers():
    """
    Prueba headers case-insensitive
    """
    print("\n=== Pruebas de headers case-insensitive ===")
    
    # Diferentes casos de Authorization header
    test_cases = [
        {'authorization': 'Bearer am9ycjphcyIjJHNkZjM0NTM0NTM0NQ=='},  # lowercase
        {'Authorization': 'Bearer am9ycjphcyIjJHNkZjM0NTM0NTM0NQ=='},  # normal
        {'AUTHORIZATION': 'Bearer am9ycjphcyIjJHNkZjM0NTM0NTM0NQ=='},  # uppercase
        {'AuThOrIzAtIoN': 'Bearer am9ycjphcyIjJHNkZjM0NTM0NTM0NQ=='},  # mixed
    ]
    
    for i, headers in enumerate(test_cases):
        event = {
            'type': 'TOKEN',
            'methodArn': 'arn:aws:execute-api:us-east-2:123456789012:abcdef123/test/POST/chat',
            'headers': headers
        }
        
        try:
            result = lambda_handler(event, None)
            effect = result['policyDocument']['Statement'][0]['Effect']
            print(f"Caso {i+1} ({list(headers.keys())[0]}): {effect}")
        except Exception as e:
            print(f"Caso {i+1} falló: {e}")

def test_performance():
    """
    Prueba básica de rendimiento
    """
    print("\n=== Prueba de rendimiento ===")
    
    import time
    
    event = {
        'type': 'TOKEN',
        'methodArn': 'arn:aws:execute-api:us-east-2:123456789012:abcdef123/test/POST/chat',
        'headers': {
            'Authorization': 'Bearer am9ycjphcyIjJHNkZjM0NTM0NTM0NQ=='
        }
    }
    
    # Ejecutar múltiples veces para medir rendimiento
    iterations = 100
    start_time = time.time()
    
    for _ in range(iterations):
        lambda_handler(event, None)
    
    end_time = time.time()
    avg_time = (end_time - start_time) / iterations * 1000  # en ms
    
    print(f"Promedio de {iterations} ejecuciones: {avg_time:.2f}ms por invocación")
    print(f"Tiempo total: {(end_time - start_time):.2f}s")

if __name__ == "__main__":
    print("Iniciando pruebas del autenticador...")
    
    test_token_validation()
    test_token_extraction()
    test_full_authorizer()
    test_case_insensitive_headers()
    test_performance()
    
    print("\n=== Todas las pruebas completadas ===")
    print("\nPara probar en AWS:")
    print("1. Deploy la aplicación: ./deploy.sh")
    print("2. Usa los ejemplos: ./api_examples_auth.sh")
    print("3. Monitorea logs: aws logs tail /aws/lambda/strands-agent-api-authorizer --follow")
