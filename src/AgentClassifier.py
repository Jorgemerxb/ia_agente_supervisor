import boto3
import json
import inspect
import os

class AgentClassifier:
    def __init__(self):
        self.bedrock = boto3.client('bedrock-runtime', region_name='us-east-1')
        
        # Palabras clave para cada agente
        self.real_estate_keywords = [
            'propiedad', 'casa', 'apartamento', 'venta', 'alquiler', 'inmueble',
            'terreno', 'precio', 'ubicación', 'metros', 'habitaciones', 'baños'
        ]
        
        self.crm_keywords = [
            'tarea', 'cita', 'reunión', 'proyecto', 'presupuesto', 'producto',
            'crear', 'editar', 'listar', 'cliente', 'contacto', 'agenda'
        ]

    def classify_quick(self, question, modelo="amazon.nova-micro-v1:0"):
        """Clasificación rápida basada en palabras clave"""
        question_lower = question.lower()
        
        real_estate_score = sum(1 for keyword in self.real_estate_keywords 
                               if keyword in question_lower)
        crm_score = sum(1 for keyword in self.crm_keywords 
                       if keyword in question_lower)
        
        if real_estate_score > crm_score:
            return "kb"
        elif crm_score > real_estate_score:
            return "mcp"
        else:
            return self.classify_with_nova(question, modelo)

    def classify_with_nova(self, question, modelo):
        """Clasificación con Nova Micro para casos ambiguos"""
        prompt = f"""Clasifica esta pregunta en una de estas categorías:
- kb: preguntas sobre propiedades, inmuebles, ventas, alquileres
- mcp: crear/editar/listar tareas, citas, reuniones, proyectos, presupuestos, productos, facturacion, eventos, inventario, productos

Pregunta: {question}

Responde solo con: kb o mcp"""

        body = {
            "messages": [  # Nova requiere messages
                {
                    "role": "user",
                    "content": [{"text": prompt}]
                }
            ],
            "inferenceConfig": {  # Nova usa inferenceConfig
                "maxTokens": 10,
                "temperature": 0.1
            }
        }
        try:
            os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'
            os.environ['AWS_REGION'] = 'us-east-1'
            response = self.bedrock.invoke_model(
                modelId=modelo, #'amazon.nova-micro-v1:0',
                body=json.dumps(body)
            )
            # r=json.dumps(response)
            response_body = json.loads(response['body'].read())
            resp_nova = response_body['output']['message']['content'][0]['text']
            print("\n\n","----------Respuesta de Nova: -----------", resp_nova ,"\n\n")
        except Exception as e:
            raise Exception(f"Error en: {inspect.currentframe().f_code.co_name}  {str(e)}")
        
        classification = resp_nova.lower()
        # classification = result['results'][0]['outputText'].strip().lower()
        # print(f"Clasificaion: ............ {classification}")
        return "kb" if "kb" in classification else "mcp"

# Uso
# classifier = AgentClassifier()

# Ejemplos
# questions = [
#     "¿Cuánto cuesta una casa de 3 habitaciones?",
#     "Crear una tarea para llamar al cliente mañana",
#     "Necesito información sobre apartamentos en venta"
# ]

# for q in questions:
#     agent = classifier.classify_quick(q)
#     print(f"Pregunta: {q}")
#     print(f"Agente: {agent}\n")
