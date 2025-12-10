import reflex as rx
import asyncio
import logging
from typing import TypedDict, Union, List, Optional
from app.utils.mongo import get_collection, grade_to_int, to_object_id
from collections import Counter

# --- CONSTANTES ---
SUBJECT_ABBREVIATIONS = {
    "Lengua y Literatura": "LL", "idiomas": "ID", "Matemáticas": "MA", "Educación Física": "EF",
    "Arte y Patrimonio": "AP", "Biología, Ambiente y Tecnología": "BA", "Geografía, Historia y Ciudadanía": "GHC",
    "Orientación Vocacional": "OV", "Grupos de Creación, recreación y producción": "CRP",
    "Grupos de Creación, Participación y Recreación": "CRP", "Wayuunaiki": "W", "Educación en Valores": "EV",
    "Física": "FI", "Química": "QU", "Formación para la Soberanía Nacional": "FSN", "Ciencias de la Tierra": "CT",
}

SUBJECTS_9_10 = ["Lengua y Literatura", "idiomas", "Matemáticas", "Educación Física", "Arte y Patrimonio", "Biología, Ambiente y Tecnología", "Geografía, Historia y Ciudadanía", "Orientación Vocacional", "Grupos de Creación, recreación y producción", "Wayuunaiki", "Educación en Valores"]
SUBJECTS_11 = ["Lengua y Literatura", "idiomas", "Matemáticas", "Educación Física", "Física", "Química", "Biología, Ambiente y Tecnología", "Geografía, Historia y Ciudadanía", "Orientación Vocacional", "Grupos de Creación, recreación y producción", "Wayuunaiki", "Educación en Valores"]
SUBJECTS_12 = SUBJECTS_11 + ["Formación para la Soberanía Nacional"]
SUBJECTS_13 = SUBJECTS_12 + ["Ciencias de la Tierra"]

# Areas para Primaria
AREAS_PRIMARIA = [
    "Formación Personal, Social y Comunicación", "Relación con otros Componentes del Ambiente", "Matematica", 
    "Ambiente, Ciencia y Tecnología", "Ciencias Sociales y Arte", "Lengua, Comunicación y Literatura", 
    "Identidad y Orientación", "Educación En Valores", "Wayuunaiki", "Inglés", "Educación Física"
]

# === FUNCION DE AYUDA PARA LIMPIAR NOTAS (CRITICO PARA VENEZUELA) ===
def safe_float(value) -> Optional[float]:
    """Convierte strings con coma o punto a float. Retorna None si falla."""
    if value is None: return None
    try:
        # Reemplazar coma por punto y convertir
        return float(str(value).replace(',', '.'))
    except (ValueError, TypeError):
        return None

# === MODELOS DE DATOS (Reflex Base Models) ===
class SubjectReportData(rx.Base):
    name: str
    m1: str
    m2: str
    m3: str
    section_average: str

class FormationAreaReport(rx.Base):
    name: str
    description: str

class BoletinData(rx.Base):
    id: str
    full_name: str
    cedula: str
    grade: str
    section: str
    school_year: str
    moment: str
    numeric_grade: int  # OJO: Esto es el GRADO ESCOLAR (ej: 7, 8, 9), no la nota.
    
    # Datos Media General
    general_average: str # Este es el PROMEDIO (Nota 0-20)
    section_general_average: str
    subjects: List[SubjectReportData]
    
    # Datos Inicial/Primaria
    resumen_fortalezas: str
    resumen_reforzar: str
    resumen_recomendaciones: str
    is_resumen_empty: bool
    left_areas: List[FormationAreaReport]
    right_areas: List[FormationAreaReport]

class StudentAverage(TypedDict):
    id: str
    name: str
    averages: dict
    overall_average: Union[float, str]
    absences: int
    attendances: int

class CoordinatorState(rx.State):
    """State for the Coordinator Dashboard."""
    
    grade_options: list[str] = ["Grupo 1", "Grupo 2", "1er Grado", "2do Grado", "3er Grado", "4to Grado", "5to Grado", "6to Grado", "1er Año", "2do Año", "3er Año", "4to Año", "5to Año"]
    section_options: list[str] = ["A", "B", "U"]
    subjects: list[str] = []
    selected_grade: str = ""
    selected_section: str = ""
    is_loading_data: bool = False
    students_data: list[StudentAverage] = []
    
    # Datos para impresión por lote
    batch_boletin_data: List[BoletinData] = []

    # --- VARIABLES COMPUTADAS ---
    @rx.var
    def class_average(self) -> float:
        if not self.students_data: return 0.0
        # Usamos safe_float para asegurar calculos correctos
        numeric = []
        for s in self.students_data:
            val = safe_float(s["overall_average"])
            if val is not None: numeric.append(val)
        
        return round(sum(numeric)/len(numeric), 1) if numeric else 0.0

    @rx.var
    def highest_average(self) -> float:
        if not self.students_data: return 0.0
        numeric = [safe_float(s["overall_average"]) for s in self.students_data if safe_float(s["overall_average"]) is not None]
        return max(numeric) if numeric else 0.0

    @rx.var
    def lowest_average(self) -> float:
        if not self.students_data: return 0.0
        numeric = [safe_float(s["overall_average"]) for s in self.students_data if safe_float(s["overall_average"]) is not None]
        return min(numeric) if numeric else 0.0

    @rx.var
    def passing_rate(self) -> str:
        if not self.students_data: return "0.0%"
        numeric = [safe_float(s["overall_average"]) for s in self.students_data if safe_float(s["overall_average"]) is not None]
        if not numeric: return "0.0%"
        passing = sum(1 for avg in numeric if avg >= 10)
        return f"{(passing/len(numeric)*100):.1f}%"

    @rx.var
    def total_absences(self) -> int:
        return sum(s.get("absences", 0) for s in self.students_data) if self.students_data else 0

    @rx.var
    def total_attendances(self) -> int:
        return sum(s.get("attendances", 0) for s in self.students_data) if self.students_data else 0

    # --- EVENTOS DE CARGA Y GESTIÓN ---

    @rx.event
    def set_selected_grade(self, grade: str):
        self.selected_grade = grade
        self.students_data = []
        grade_int = grade_to_int(grade)
        if grade_int >= 9:
             if grade_int in [9, 10]: self.subjects = [SUBJECT_ABBREVIATIONS.get(s, s) for s in SUBJECTS_9_10]
             elif grade_int == 11: self.subjects = [SUBJECT_ABBREVIATIONS.get(s, s) for s in SUBJECTS_11]
             elif grade_int == 12: self.subjects = [SUBJECT_ABBREVIATIONS.get(s, s) for s in SUBJECTS_12]
             elif grade_int == 13: self.subjects = [SUBJECT_ABBREVIATIONS.get(s, s) for s in SUBJECTS_13]
             self.section_options = ["A", "B"]
        else:
             self.subjects = [] 
             self.section_options = ["U", "A", "B"]

    @rx.event
    def set_selected_section(self, section: str):
        self.selected_section = section
        self.students_data = []

    @rx.event
    async def load_students_for_section(self):
        if not self.selected_grade or not self.selected_section: return
        self.is_loading_data = True
        self.students_data = []
        yield
        
        grade_int = grade_to_int(self.selected_grade)
        
        try:
            students_col = get_collection("2025-2026")
            students_cursor = students_col.find({"estudiante_grado": grade_int, "estudiante_seccion": self.selected_section})
            student_list = list(students_cursor)
            student_cedulas = [s.get("estudiante_cedula") for s in student_list if s.get("estudiante_cedula")]
            real_students = []

            # LÓGICA MEDIA (Grados 9+)
            if grade_int > 8:
                calif_col = get_collection("calificaciones_lapsos")
                calif_docs = list(calif_col.find({"estudiante_cedula": {"$in": student_cedulas}}))
                calif_map = {f"{doc['estudiante_cedula']}-{doc['materia']}": doc for doc in calif_docs}

                subjects_to_query = []
                if grade_int in [9, 10]: subjects_to_query = SUBJECTS_9_10
                elif grade_int == 11: subjects_to_query = SUBJECTS_11
                elif grade_int == 12: subjects_to_query = SUBJECTS_12
                elif grade_int == 13: subjects_to_query = SUBJECTS_13

                for student_doc in student_list:
                    cedula = student_doc.get("estudiante_cedula")
                    if not cedula: continue
                    averages = {}
                    total_score = 0
                    num_subjects_with_score = 0

                    for subject_full_name in subjects_to_query:
                        calif_doc = None
                        candidates = [subject_full_name, "Grupos de Creación, Participación y Recreación", "Grupos de Creación, recreación y producción"]
                        for cand in candidates:
                            calif_doc = calif_map.get(f"{cedula}-{cand}")
                            if calif_doc: break
                        
                        subject_abbr = SUBJECT_ABBREVIATIONS.get(subject_full_name, subject_full_name)
                        if calif_doc and "primer_momento" in calif_doc and "promedio" in calif_doc["primer_momento"]:
                            score = calif_doc["primer_momento"]["promedio"]
                            # --- CORRECCION: USAR SAFE_FLOAT PARA EVITAR CRASH CON COMAS ---
                            score_val = safe_float(score)
                            
                            if score_val is not None:
                                averages[subject_abbr] = round(score_val)
                                total_score += score_val
                                num_subjects_with_score += 1
                            else:
                                averages[subject_abbr] = "N/A"
                        else: 
                            averages[subject_abbr] = "N/A"

                    overall = round(total_score / num_subjects_with_score) if num_subjects_with_score > 0 else "N/A"
                    first_name = student_doc.get("estudiante_nombres", "").split(" ")[0]
                    last_name = student_doc.get("estudiante_apellidos", "").split(" ")[0]
                    real_students.append({
                        "id": str(student_doc.get("_id")), "cedula": cedula, "name": f"{first_name} {last_name}".title(),
                        "averages": averages, "overall_average": overall,
                        "absences": student_doc.get("inasistencias", 0), "attendances": student_doc.get("asistencias", 0),
                    })
            
            # LÓGICA PRIMARIA (Grados < 9)
            else:
                calif_col = get_collection("calificaciones_inic_prim")
                calif_docs = list(calif_col.find({"estudiante_cedula": {"$in": student_cedulas}}))
                calif_map = {doc['estudiante_cedula']: doc for doc in calif_docs}
                
                for student_doc in student_list:
                    cedula = student_doc.get("estudiante_cedula")
                    if not cedula: continue
                    averages = {}
                    calif_doc = calif_map.get(cedula)
                    
                    if calif_doc:
                        averages["_full_doc"] = calif_doc

                    first_name = student_doc.get("estudiante_nombres", "").split(" ")[0]
                    last_name = student_doc.get("estudiante_apellidos", "").split(" ")[0]
                    real_students.append({
                        "id": str(student_doc.get("_id")), "cedula": cedula, "name": f"{first_name} {last_name}".title(),
                        "averages": averages, "overall_average": "N/A",
                        "absences": student_doc.get("inasistencias", 0), "attendances": student_doc.get("asistencias", 0),
                    })

            real_students.sort(key=lambda x: int(x["cedula"]) if x["cedula"].isdigit() else x["cedula"])
            self.students_data = real_students

        except Exception as e:
            logging.exception(f"Error loading: {e}")
            self.students_data = []
        
        self.is_loading_data = False

    # (Mantén tus funciones auxiliares vacías si las tienes en otro lado, o inclúyelas)
    @rx.event
    def set_average_local(self, cedula: str, subject_abbr: str, new_average: str): pass 
    @rx.event
    def set_primary_grade_local(self, cedula: str, subject: str, new_grade: str): pass 
    @rx.event(background=True)
    async def save_primary_grade(self, cedula: str, subject: str): pass 
    @rx.event(background=True)
    async def save_average(self, cedula: str, subject_abbr: str): pass 
    @rx.event
    def set_attendance_local(self, student_id: str, field: str, value: str): pass 
    @rx.event(background=True)
    async def save_attendance(self, student_id: str, field: str): pass 
    @rx.event
    def export_report(self): pass 
    @rx.event
    def export_report_excel(self): pass 
    @rx.event
    async def generate_student_report(self, student_id: str): yield rx.redirect("/boletin")
    @rx.event
    async def go_to_student_performance(self, student_id: str): yield rx.redirect("/student-performance")

    # === GENERACIÓN DE BOLETINES POR LOTE (LOGICA DE LLENADO) ===
    @rx.event
    async def generate_batch_report(self):
        if not self.students_data:
             yield rx.toast("No hay estudiantes cargados.", status="warning")
             return

        self.is_loading_data = True
        yield
        
        grade_int = grade_to_int(self.selected_grade)
        new_batch_list = []

        # --- CASO 1: MEDIA GENERAL (Tabla de Notas) ---
        if grade_int >= 9:
            if grade_int in [9, 10]: subjects_list = SUBJECTS_9_10
            elif grade_int == 11: subjects_list = SUBJECTS_11
            elif grade_int == 12: subjects_list = SUBJECTS_12
            elif grade_int == 13: subjects_list = SUBJECTS_13
            else: subjects_list = []

            # Calculo Promedio Seccion
            sec_avgs = {}
            for subj in subjects_list:
                abbr = SUBJECT_ABBREVIATIONS.get(subj, subj)
                vals = []
                for s in self.students_data:
                    # Usar safe_float aqui tambien
                    v = safe_float(s["averages"].get(abbr))
                    if v is not None: vals.append(v)
                
                sec_avgs[abbr] = str(round(sum(vals)/len(vals))) if vals else "N/A"

            for student in self.students_data:
                formatted_subjs = []
                scores = []
                for subj in subjects_list:
                    abbr = SUBJECT_ABBREVIATIONS.get(subj, subj)
                    raw_val = student["averages"].get(abbr, "N/A")
                    val_float = safe_float(raw_val)
                    
                    formatted_subjs.append(SubjectReportData(
                        name=subj, 
                        m1=str(raw_val), 
                        m2="N/A", 
                        m3="N/A", 
                        section_average=sec_avgs.get(abbr, "-")
                    ))
                    if val_float is not None: scores.append(val_float)
                
                # --- CALCULO CRITICO DEL PROMEDIO GENERAL ---
                # Si scores esta vacio, es N/A. Si tiene datos, redondeamos el promedio.
                gen_avg_val = round(sum(scores)/len(scores)) if scores else "N/A"
                gen_avg_str = str(gen_avg_val) # Convertir a string para el frontend

                new_batch_list.append(BoletinData(
                    id=student["id"], full_name=student["name"], cedula=student.get("cedula", ""),
                    grade=self.selected_grade, section=self.selected_section, school_year="2025-2026", moment="1",
                    
                    # AQUÍ ESTA LA CLAVE: 
                    # numeric_grade es el AÑO (ej: 11)
                    # general_average es la NOTA (ej: 18)
                    numeric_grade=grade_int, 
                    general_average=gen_avg_str, 
                    
                    section_general_average=str(self.class_average),
                    subjects=formatted_subjs,
                    resumen_fortalezas="", resumen_reforzar="", resumen_recomendaciones="", is_resumen_empty=True,
                    left_areas=[], right_areas=[]
                ))

        # --- CASO 2: INICIAL Y PRIMARIA (Descriptivo) ---
        else:
            areas_to_show = AREAS_PRIMARIA
            mid_point = 3 if grade_int <= 4 else 5 

            for student in self.students_data:
                left_objs = []
                right_objs = []
                
                full_doc = student["averages"].get("_full_doc", {})
                areas_data = full_doc.get("areas_de_formacion", {})
                resumen_data = full_doc.get("resumen_actuacion", {})

                fort = resumen_data.get("fortalezas", "")
                reforz = resumen_data.get("a_reforzar", "")
                recom = resumen_data.get("recomendaciones", "")
                is_empty = not (fort or reforz or recom)

                for idx, area_name in enumerate(areas_to_show):
                    desc = "Sin información registrada."
                    if area_name in areas_data:
                        desc = areas_data[area_name].get("primer_momento", {}).get("informe_descriptivo", "") or desc
                    else:
                        for k, v in areas_data.items():
                            if k.lower() == area_name.lower():
                                desc = v.get("primer_momento", {}).get("informe_descriptivo", "") or desc
                                break
                    
                    area_obj = FormationAreaReport(name=area_name, description=desc)
                    if idx < mid_point: left_objs.append(area_obj)
                    else: right_objs.append(area_obj)

                new_batch_list.append(BoletinData(
                    id=student["id"], full_name=student["name"], cedula=student.get("cedula", ""),
                    grade=self.selected_grade, section=self.selected_section, school_year="2025-2026", moment="1",
                    numeric_grade=grade_int, general_average="", section_general_average="", subjects=[],
                    resumen_fortalezas=fort, resumen_reforzar=reforz, resumen_recomendaciones=recom, is_resumen_empty=is_empty,
                    left_areas=left_objs, right_areas=right_objs
                ))

        self.batch_boletin_data = new_batch_list
        self.is_loading_data = False
        yield rx.redirect("/boletines-lote")