import reflex as rx
from typing import TypedDict, List, Any
from app.states.main_state import GRADE_MAP
from app.utils import mongo
# IMPORTACIÓN DE TU LIBRERÍA LOCAL
from app.boletin_ai import GeneradorBoletin

# Listas de áreas de formación
AREAS_1_2 = [
    "Formación Personal, Social y Comunicación",
    "Relación con otros Componentes del Ambiente",
    "Educación En Valores",
    "Wayuunaiki",
    "Inglés",
    "Educación Física",
]

AREAS_3_8 = [
    "Matematica",
    "Ambiente, Ciencia y Tecnología",
    "Ciencias Sociales y Arte",
    "Lengua, Comunicación y Literatura",
    "Identidad y Orientación",
    "Educación En Valores",
    "Wayuunaiki",
    "Inglés",
    "Educación Física",
]


class SubjectData(TypedDict):
    """Datos de una asignatura para el boletín."""
    name: str
    m1: str
    m2: str
    m3: str
    sec_m1: str
    sec_m2: str
    sec_m3: str
    # CAMBIO 1: Agregado para soportar la columna PS (Promedio Sección por materia)
    section_average: str 


class ChartData(TypedDict):
    """Datos para los gráficos de barras."""
    name: str
    student: int
    section: int


class StudentState(rx.State):
    """Estado para almacenar los datos del boletín de un estudiante."""
    # Información del estudiante
    full_name: str = ""
    cedula: str = ""
    grade_level: str = ""
    section: str = ""
    school_year: str = "2025-2026"
    school_name: str = "U.E.P.Arq. Bilingüe  \"Pbro. Ender E. Ávila\""
    education_level: str = "Educación Primaria y Media General"
    teacher_observations: str = "Observaciones del docente..."

    # Datos de calificaciones
    current_subjects: List[SubjectData] = []
    current_moment: int = 1

    # Datos para gráficos
    chart_data: List[ChartData] = []
    
    # Promedios Generales
    general_average: str = ""
    # CAMBIO 2: Agregado para solucionar el AttributeError
    section_general_average: str = "" 

    general_chart_data: List[ChartData] = []

    # New variable to hold all subjects for the grade (full names)
    all_subjects_for_grade: List[str] = []

    resumen_actuacion: dict[str, str] = {
        "fortalezas": "",
        "a_reforzar": "",
        "recomendaciones": "",
    }
    descriptive_reports: dict[str, str] = {}

    @rx.var
    def numeric_grade(self) -> int:
        """Devuelve el nivel de grado numérico."""
        return GRADE_MAP.get(self.grade_level, 0)
    
    @rx.var
    def current_formation_areas(self) -> list[str]:
        """Devuelve las áreas de formación según el grado."""
        if self.numeric_grade <= 4:
            return AREAS_1_2
        if self.numeric_grade < 9:
            return AREAS_3_8
        return []

    @rx.var
    def left_page_areas(self) -> list[str]:
        """Devuelve las áreas para la página izquierda del boletín."""
        areas = self.current_formation_areas
        if self.numeric_grade <= 4:
            return areas[:3]
        return areas[:5]

    @rx.var
    def right_page_areas(self) -> list[str]:
        """Devuelve las áreas para la página derecha del boletín."""
        areas = self.current_formation_areas
        if self.numeric_grade <= 4:
            return areas[3:]
        return areas[5:]

    @rx.var
    def is_resumen_actuacion_empty(self) -> bool:
        """Comprueba si el resumen de actuación está completamente vacío."""
        # Se asegura que la comprobación no falle si el texto tiene espacios
        return (
            self.resumen_actuacion.get("fortalezas", "").strip() == ""
            and self.resumen_actuacion.get("a_reforzar", "").strip() == ""
            and self.resumen_actuacion.get("recomendaciones", "").strip() == ""
        )

    async def generate_descriptive_reports(self):
        """Genera informes descriptivos usando el Motor Local (Sin Gemini)."""
        areas = self.current_formation_areas
        if not areas:
            return

        # 1. Validación de Grado
        if self.numeric_grade >= 9:
            self.descriptive_reports = {area: "No aplica para este grado." for area in areas}
            return

        # 2. Validación de Cédula
        if not self.cedula:
            self.descriptive_reports = {area: "Error: Cédula no disponible." for area in areas}
            return

        self.descriptive_reports = {area: "Consultando base de datos..." for area in areas}
        yield

        # 3. Determinar Momento Actual (Base de datos key)
        MOMENT_MAP = {1: "primer_momento", 2: "segundo_momento", 3: "tercer_momento"}
        db_moment_key = MOMENT_MAP.get(self.current_moment)

        if not db_moment_key:
            self.descriptive_reports = {area: "Error: Momento inválido." for area in areas}
            return

        try:
            # 4. Obtener datos de MongoDB
            collection = mongo.get_collection("calificaciones_inic_prim")
            student_doc = collection.find_one({"estudiante_cedula": self.cedula})

            if not student_doc:
                self.descriptive_reports = {area: f"Sin datos para C.I. {self.cedula}." for area in areas}
                self.resumen_actuacion = {
                    "fortalezas": "No se encontraron datos para el estudiante.",
                    "a_reforzar": "",
                    "recomendaciones": "",
                }
                return

            # Populate performance summary from DB (CORREGIDO: Busca resumen en el nivel raíz del documento)
            resumen_db = student_doc.get("resumen_actuacion", {}) 

            self.resumen_actuacion = {
                "fortalezas": resumen_db.get("fortalezas", ""),
                "a_reforzar": resumen_db.get("a_reforzar", ""),
                "recomendaciones": resumen_db.get("recomendaciones", ""),
            }

            self.descriptive_reports = {area: "Generando redacción..." for area in areas}
            yield

            # 5. Preparar datos para el Motor de Redacción Local
            datos_para_motor = {
                "estudiante_cedula": self.cedula,
                "areas_de_formacion": {}
            }

            raw_areas_db = student_doc.get("areas_de_formacion", {})
            
            # Normalizamos claves para evitar problemas de mayúsculas/espacios/acentos (Mejor coincidencia)
            normalized_db_areas = {k.strip(): v for k, v in raw_areas_db.items()}

            for area_ui in areas:
                # Buscamos el área en la BD (coincidencia exacta o aproximada)
                area_data = normalized_db_areas.get(area_ui)
                
                # Si no existe tal cual, intentamos búsqueda insensible a mayúsculas
                if not area_data:
                    for db_key, db_val in normalized_db_areas.items():
                        if db_key.lower() == area_ui.lower():
                            area_data = db_val
                            break
                
                if area_data:
                    # Extraemos SOLO la data del momento actual
                    moment_data = area_data.get(db_moment_key)
                    
                    if moment_data:
                        # TRUCO: Pasamos los datos del momento actual bajo la clave 'primer_momento'
                        # porque el GeneradorBoletin itera buscando esa clave específica por defecto.
                        datos_para_motor["areas_de_formacion"][area_ui] = {
                            "primer_momento": moment_data
                        }

            # 6. Ejecutar el Motor de IA Local
            motor = GeneradorBoletin()
            reportes_generados = motor.procesar_datos(datos_para_motor)

            # 7. Actualizar el estado con los resultados
            new_reports = {}
            for area in areas:
                texto = reportes_generados.get(area)
                if texto:
                    new_reports[area] = texto
                else:
                    new_reports[area] = "No hay actividades registradas para generar informe."
            
            self.descriptive_reports = new_reports

        except Exception as e:
            error_msg = f"Error interno: {str(e)}"
            print(f"Error en generación local: {e}")
            self.descriptive_reports = {area: error_msg for area in areas}