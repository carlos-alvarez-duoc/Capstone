from django import template

register = template.Library()

@register.filter
def lower_color(value):
    """
    Convierte el nivel de riesgo (ALTO, MEDIO, BAJO, CRITICO) 
    a una clase de color estándar de Bootstrap (danger, warning, etc.).
    """
    
    mapping = {
        'BAJO': 'success',    
        'MEDIO': 'warning',   
        'ALTO': 'danger',     
        'CRITICO': 'dark',    
    }
    
    return mapping.get(str(value).upper(), 'secondary')

@register.filter
def get_total_fichas(hijos):
    """Calcula la suma total de fichas clínicas de todos los hijos en una lista."""
    total = 0
    for hijo in hijos:
        total += hijo.fichas.count() 
    return total