from datetime import datetime, timedelta
# import re
import calendar
# import pytz

class TemporalParser:
    def __init__(self):
        #self.now = datetime.now()
        self.now = self.now - timedelta(hours=6)
        self.months = {
            'enero': 1, 'febrero': 2, 'marzo': 3, 'abril': 4, 'mayo': 5, 'junio': 6,
            'julio': 7, 'agosto': 8, 'septiembre': 9, 'octubre': 10, 'noviembre': 11, 'diciembre': 12
        }
        self.weekdays = {
            'lunes': 0, 'martes': 1, 'miércoles': 2, 'jueves': 3, 'viernes': 4, 'sábado': 5, 'domingo': 6
        }

    def parse_temporal_reference(self, text):
        text = text.lower().strip()
        
        # Casos específicos
        if 'anteayer' in text:
            return self.now - timedelta(days=2)
        elif 'ayer' in text:
            return self.now - timedelta(days=1)
        elif 'hoy' in text:
            return self.now
        elif 'mañana' in text:
            return self.now + timedelta(days=1)
        elif 'pasado mañana' in text:
            return self.now + timedelta(days=2)
        
        # Próximo día de la semana
        for day, num in self.weekdays.items():
            if f'siguiente {day}' in text or f'próximo {day}' in text:
                days_ahead = num - self.now.weekday()
                if days_ahead <= 0:
                    days_ahead += 7
                return self.now + timedelta(days=days_ahead)
        
        # Semanas
        if 'siguiente semana' in text or 'próxima semana' in text:
            return self.now + timedelta(weeks=1)
        elif 'semana pasada' in text:
            return self.now - timedelta(weeks=1)
        
        # Meses
        if 'final del mes anterior' in text:
            first_day = self.now.replace(day=1)
            last_month = first_day - timedelta(days=1)
            return last_month.replace(day=calendar.monthrange(last_month.year, last_month.month)[1])
        
        elif 'principio del mes siguiente' in text:
            if self.now.month == 12:
                return datetime(self.now.year + 1, 1, 1)
            else:
                return datetime(self.now.year, self.now.month + 1, 1)
        
        # Mediados de mes específico
        for month_name, month_num in self.months.items():
            if f'mediados de {month_name}' in text:
                year = self.now.year
                if month_num < self.now.month:
                    year += 1
                return datetime(year, month_num, 15)
        
        return self.now

# def fecha_actual():
#     # timezone = pytz.timezone("America/Mexico_City")
#     ahora = datetime.now()
#     fecha_formateada = ahora.strftime("%A, %d de %B de %Y - %H:%M:%S")
#     return fecha_formateada

def get_temporal_context(user_input):
    parser = TemporalParser()
    
    # Buscar referencias temporales en el input
    temporal_phrases = [
        'anteayer', 'ayer', 'hoy', 'mañana', 'pasado mañana',
        'siguiente semana', 'próxima semana', 'semana pasada',
        'final del mes anterior', 'principio del mes siguiente',
        'siguiente lunes', 'siguiente martes', 'siguiente miércoles',
        'siguiente jueves', 'siguiente viernes', 'siguiente sábado', 'siguiente domingo',
        'mediados de enero', 'mediados de febrero', 'mediados de marzo',
        'mediados de abril', 'mediados de mayo', 'mediados de junio',
        'mediados de julio', 'mediados de agosto', 'mediados de septiembre',
        'mediados de octubre', 'mediados de noviembre', 'mediados de diciembre'
    ]
    
    context = f"Fecha y hora actual: {parser.now.strftime('%A, %Y-%m-%d %H:%M:%S')}\n"
    
    for phrase in temporal_phrases:
        if phrase in user_input.lower():
            parsed_date = parser.parse_temporal_reference(phrase)
            context += f"'{phrase}' se refiere a: {parsed_date.strftime('%A, %Y-%m-%d %H:%M:%S')}\n"
    
    return context
