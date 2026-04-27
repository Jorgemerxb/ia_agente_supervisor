import os

class limpia_respuestas:
    # def __init__(self):
    # def parse_temporal_reference(self, text):

    def limpia_texto(self, text):
        text_limpio = text.replace('**Resultado de la búsqueda:**\n\n', '').replace('  ', ' ')
        return text_limpio

