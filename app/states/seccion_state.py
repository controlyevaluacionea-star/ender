import reflex as rx
from typing import List, Dict, TypedDict
from app.states.main_state import GRADE_MAP
from app.utils import mongo
from app.boletin_ai import GeneradorBoletin
from app.states.student_state import AREAS_1_2, AREAS_3_8



class StudentReportData(TypedDict):
    full_name: str
    cedula: str
    grade_level: str
    section: str
    school_year: str
    current_moment: int
    resumen_actuacion: Dict[str, str]
    descriptive_reports: Dict[str, str]
    left_page_areas: List[str]
    right_page_areas: List[str]

class SeccionState(rx.State):
    """Estado para la generación de boletines por sección."""

    # Opciones para los menús de selección
    grades: List[str] = list(GRADE_MAP.keys())
    sections: List[str] = ["U", "A", "B", "C"]

    # Valores seleccionados
    selected_grade: str = ""
    selected_section: str = ""
    selected_moment: int = 1

    # Datos de los boletines
    student_reports: List[StudentReportData] = []

    # Indicadores de estado
    is_loading: bool = False
    progress: int = 0

    def on_grade_select(self, grade: str):
        """Maneja la selección de un grado."""
        self.selected_grade = grade

    def on_section_select(self, section: str):
        """Maneja la selección de una sección."""
        self.selected_section = section
    
    def on_moment_select(self, moment: str):
        """Maneja la selección de un momento."""
        self.selected_moment = int(moment)

    async def generate_section_reports(self):
        """
        Genera los datos de los boletines para todos los estudiantes
        de la sección seleccionada.
        """
        if not self.selected_grade or not self.selected_section:
            return

        self.is_loading = True
        self.student_reports = []
        self.progress = 0
        yield

        # 1. Obtener la lista de estudiantes de la sección
        students_collection = mongo.get_collection("estudiantes")
        student_cursor = students_collection.find({
            "grado": self.selected_grade,
            "seccion": self.selected_section
        })
        student_list = list(student_cursor)
        
        if not student_list:
            self.is_loading = False
            yield
            return

        # 2. Preparar para la generación
        reports = []
        total_students = len(student_list)
        calificaciones_collection = mongo.get_collection("calificaciones_inic_prim")
        motor = GeneradorBoletin()
        MOMENT_MAP = {1: "primer_momento", 2: "segundo_momento", 3: "tercer_momento"}
        db_moment_key = MOMENT_MAP.get(self.selected_moment)

        if not db_moment_key:
            self.is_loading = False
            # TODO: Add user-facing error
            return

        # Determinar áreas de formación para el grado
        numeric_grade = GRADE_MAP.get(self.selected_grade, 0)
        if numeric_grade <= 4:
            formation_areas = AREAS_1_2
        elif numeric_grade < 9:
            formation_areas = AREAS_3_8
        else:
            formation_areas = []

        # 3. Iterar sobre cada estudiante para obtener sus datos
        for i, student in enumerate(student_list):
            cedula = student.get("cedula_estudiante")
            if not cedula:
                continue

            report_data = {
                "full_name": student.get("nombre_completo", "N/A"),
                "cedula": cedula,
                "grade_level": self.selected_grade,
                "section": self.selected_section,
                "school_year": "2025-2026",
                "current_moment": self.selected_moment,
                "resumen_actuacion": {},
                "descriptive_reports": {},
                "left_page_areas": [],
                "right_page_areas": [],
            }

            student_doc = calificaciones_collection.find_one({"estudiante_cedula": cedula})

            if student_doc and formation_areas:
                # Obtener Resumen de Actuación
                moment_doc = student_doc.get(db_moment_key, {})
                resumen_db = moment_doc.get("resumen_actuacion", {})
                report_data["resumen_actuacion"] = {
                    "fortalezas": resumen_db.get("fortalezas", ""),
                    "a_reforzar": resumen_db.get("a_reforzar", ""),
                    "recomendaciones": resumen_db.get("recomendaciones", ""),
                }

                # Generar Informes Descriptivos
                datos_para_motor = {"estudiante_cedula": cedula, "areas_de_formacion": {}}
                raw_areas_db = student_doc.get("areas_de_formacion", {})
                normalized_db_areas = {k.strip(): v for k, v in raw_areas_db.items()}

                for area_ui in formation_areas:
                    area_data = normalized_db_areas.get(area_ui)
                    if not area_data:
                        for db_key, db_val in normalized_db_areas.items():
                            if db_key.lower() == area_ui.lower():
                                area_data = db_val
                                break
                    
                    if area_data:
                        moment_data = area_data.get(db_moment_key)
                        if moment_data:
                            datos_para_motor["areas_de_formacion"][area_ui] = {"primer_momento": moment_data}
                
                reportes_generados = motor.procesar_datos(datos_para_motor)
                new_reports = {}
                for area in formation_areas:
                    new_reports[area] = reportes_generados.get(area, "No hay actividades registradas para generar informe.")
                report_data["descriptive_reports"] = new_reports
            
            # Dividir áreas para el layout
            if numeric_grade <= 4:
                report_data["left_page_areas"] = formation_areas[:3]
                report_data["right_page_areas"] = formation_areas[3:]
            else:
                report_data["left_page_areas"] = formation_areas[:5]
                report_data["right_page_areas"] = formation_areas[5:]


            reports.append(report_data)
            self.progress = int(((i + 1) / total_students) * 100)
            yield

        self.student_reports = reports
        self.is_loading = False