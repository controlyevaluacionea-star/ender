import os
import logging
from pymongo import MongoClient
from pymongo.collection import Collection
from typing import Optional, Union
from app.pages.performance.constants import SUBJECT_MAPPING, normalize_string

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MongoService:
    _instance = None
    _client = None
    _db = None
    GRADE_MAP = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MongoService, cls).__new__(cls)
        return cls._instance

    def connect(self):
        if not self._client:
            uri = os.getenv("MONGODB_URI")
            logger.info(f"MONGODB_URI: {uri}")
            try:
                self._client = MongoClient("mongodb+srv://ender:ender2024@cluster0.oarsibs.mongodb.net/")
                self._db = self._client.get_database("enderavila")
                logger.info("Connected to MongoDB successfully")
            except Exception as e:
                logger.exception(f"Failed to connect to MongoDB: {e}")

    def get_students(
        self, limit: int = 0, grado: int | None = None, seccion: str | None = None
    ) -> list[dict]:
        """
        Fetch students from the '2025-2026' collection.
        Returns a list of student dictionaries.
        Optionally filter by grade and section.
        """
        self.connect()
        if self._db is None:
            return []
        try:
            collection = self._db.get_collection("2025-2026")
            projection = {
                "estudiante_nombres": 1,
                "estudiante_apellidos": 1,
                "estudiante_cedula": 1,
                "estudiante_grado": 1,
                "estudiante_seccion": 1,
                "estudiante_genero": 1,
                "_id": 0,
            }
            query = {}
            if grado is not None:
                try:
                    query["estudiante_grado"] = int(grado)
                except (ValueError, TypeError) as e:
                    logger.exception(
                        f"Invalid grade type passed to get_students: {grado}. Error: {e}"
                    )
                    query["estudiante_grado"] = grado
            if seccion:
                query["estudiante_seccion"] = seccion
            logger.info(f"Fetching students with query: {query}, limit: {limit}")
            cursor = collection.find(query, projection).sort("estudiante_apellidos", 1)
            if limit > 0:
                cursor = cursor.limit(limit)
            results = list(cursor)
            logger.info(f"Found {len(results)} students matching query")
            return results
        except Exception as e:
            logger.exception(f"Error fetching students: {e}")
            return []

    def get_grades(self) -> list[int]:
        """Fetch all distinct grades available. Handles mixed types safely."""
        self.connect()
        if self._db is None:
            return []
        try:
            collection = self._db.get_collection("2025-2026")
            grades = collection.distinct("estudiante_grado")
            valid_grades = set()
            for g in grades:
                if g is None:
                    continue
                try:
                    val = int(str(g).strip())
                    valid_grades.add(val)
                except (ValueError, TypeError) as e:
                    logger.exception(f"Skipping invalid grade value '{g}': {e}")
                    continue
            return sorted(list(valid_grades))
        except Exception as e:
            logger.exception(f"Error fetching grades: {e}")
            return []

    def get_sections(self, grado: int | None = None) -> list[str]:
        """Fetch available sections, optionally filtered by grade."""
        self.connect()
        if self._db is None:
            return []
        try:
            collection = self._db.get_collection("2025-2026")
            query = {}
            if grado is not None:
                try:
                    query["estudiante_grado"] = int(grado)
                except (ValueError, TypeError) as e:
                    logger.exception(
                        f"Invalid grade type passed to get_sections: {grado}. Error: {e}"
                    )
                    query["estudiante_grado"] = grado
            logger.info(f"Fetching sections with query: {query}")
            sections = collection.distinct("estudiante_seccion", query)
            result = sorted([s for s in sections if s])
            logger.info(f"Found sections: {result}")
            return result
        except Exception as e:
            logger.exception(f"Error fetching sections: {e}")
            return []

    def _get_grades_collection(self, grade: int) -> Collection:
        """Helper to return the correct grades collection based on the grade level."""
        if grade > 8: # Assuming grades >= 8 are high school
            return self._db.get_collection("calificaciones_lapsos")
        else:
            return self._db.get_collection("calificaciones_inic_prim")

    def get_student_grades(self, cedula: str, grade: Optional[Union[int, str]] = None) -> dict:
        """
        Fetch grades for a specific student.
        Selects collection based on the provided grade.
        For high school (grade >= 8), it fetches multiple documents (one per subject)
        and consolidates them into a single dictionary under 'areas_de_formacion'.
        """
        self.connect()
        if self._db is None:
            return {}

        grade_int = None
        if grade is not None:
            try:
                grade_int = int(grade)
            except (ValueError, TypeError):
                logger.warning(f"Invalid grade '{grade}' for cedula {cedula}. Cannot determine grade.")
        else:
            # Fallback to fetch grade from the student record if not provided
            students_collection = self._db.get_collection("2025-2026")
            student_doc = students_collection.find_one({"estudiante_cedula": cedula}, {"estudiante_grado": 1})
            if student_doc and student_doc.get("estudiante_grado"):
                try:
                    grade_int = int(student_doc.get("estudiante_grado"))
                except (ValueError, TypeError):
                    logger.warning(f"Invalid grade '{student_doc.get('estudiante_grado')}' in student record.")

        if grade_int is None:
            logger.warning(f"Could not determine grade for student {cedula}. Returning empty grades.")
            return {}

        try:
            is_high_school = grade_int >= 8
            collection = self._get_grades_collection(grade_int)
            logger.info(f"[MongoService] get_student_grades: cedula={cedula} grade_int={grade_int} is_high_school={is_high_school} using_collection={collection.name if collection is not None else None}")

            if is_high_school:
                # High school: multiple docs per student, consolidate them.
                grades_cursor = list(collection.find({"estudiante_cedula": cedula}, {"_id": 0}))

                logger.info(f"[MongoService] get_student_grades: found {len(grades_cursor)} documents for cedula={cedula}")

                consolidated_grades = {
                    "estudiante_cedula": cedula,
                    "areas_de_formacion": {}
                }

                for doc in grades_cursor:
                    materia = doc.get("materia")
                    if materia:
                        # The document for each subject is what we want inside the area
                        consolidated_grades["areas_de_formacion"][materia] = doc

                if consolidated_grades["areas_de_formacion"]:
                    logger.info(f"[MongoService] get_student_grades: areas keys={list(consolidated_grades['areas_de_formacion'].keys())}")
                    return consolidated_grades
                else:
                    logger.info(f"[MongoService] get_student_grades: no areas found for cedula={cedula}")
                    return {}
            
            else:
                # Primary/Initial: one doc per student.
                grades = collection.find_one({"estudiante_cedula": cedula}, {"_id": 0})
                return grades if grades else {}

        except Exception as e:
            logger.exception(f"Error fetching grades for cedula {cedula} and grade {grade}: {e}")
            return {}

    def calculate_average(self, grades_data: dict, is_high_school: bool = False) -> float:
        """
        Calculate the average grade for a student based on their grades document.
        Iterates through all areas and activities.
        Handles both literal (A-E) and numeric (0-20) grades.
        """
        if not grades_data or "areas_de_formacion" not in grades_data:
            return 0.0
        total_points = 0
        count = 0
        areas = grades_data.get("areas_de_formacion", {})
        for area_name, area_data in areas.items():
            if not isinstance(area_data, dict):
                continue

            if is_high_school:
                # For high school, assume numeric grades (0-20)
                # Check for lapso structure (lapso_1, lapso_2, lapso_3)
                for lapso_key in ["lapso_1", "lapso_2", "lapso_3"]:
                    lapso_data = area_data.get(lapso_key)
                    if isinstance(lapso_data, dict):
                        actividades = lapso_data.get("actividades", [])
                        if isinstance(actividades, list):
                            for activity in actividades:
                                calificacion = activity.get("calificacion")
                                if isinstance(calificacion, (int, float)):
                                    total_points += calificacion
                                    count += 1
                                elif isinstance(calificacion, str) and calificacion.isdigit():
                                    total_points += float(calificacion)
                                    count += 1
            else: # Primary/Initial grades (A-E literals)
                momento = area_data.get("primer_momento") # Assuming primary uses "primer_momento"
                if isinstance(momento, dict):
                    actividades = momento.get("actividades", [])
                    if isinstance(actividades, list):
                        for activity in actividades:
                            calificacion = activity.get("calificacion", "").upper().strip()
                            if calificacion in self.GRADE_MAP:
                                total_points += self.GRADE_MAP[calificacion]
                                count += 1
        return round(total_points / count, 2) if count > 0 else 0.0

    def calculate_student_subject_averages(self, grades_data: dict, is_high_school: bool = False) -> dict[str, float]:
        """
        Calculate the average for each subject area for a student.
        """
        if not grades_data or "areas_de_formacion" not in grades_data:
            return {}

        subject_averages = {}
        areas = grades_data.get("areas_de_formacion", {})

        for area_name, area_data in areas.items():
            if not isinstance(area_data, dict):
                continue

            total_points = 0
            count = 0
            
            if is_high_school:
                # For high school, the average is often pre-calculated per "lapso"
                # Here we will check 'promedio' in each lapso, or calculate if not present
                for lapso_key in ["lapso_1", "lapso_2", "lapso_3"]:
                    lapso_data = area_data.get(lapso_key, {})
                    if isinstance(lapso_data, dict):
                        if "promedio" in lapso_data and isinstance(lapso_data["promedio"], (int, float)):
                            total_points += lapso_data["promedio"]
                            count += 1
                        else:
                            # Fallback to calculating from activities if 'promedio' is missing
                            lapso_total = 0
                            lapso_count = 0
                            actividades = lapso_data.get("actividades", [])
                            if isinstance(actividades, list):
                                for activity in actividades:
                                    calificacion = activity.get("calificacion")
                                    if isinstance(calificacion, (int, float)):
                                        lapso_total += calificacion
                                        lapso_count += 1
                                    elif isinstance(calificacion, str) and calificacion.isdigit():
                                        lapso_total += float(calificacion)
                                        lapso_count += 1
                            if lapso_count > 0:
                                total_points += lapso_total / lapso_count
                                count += 1
            else:  # Primary/Initial grades (A-E literals)
                momento = area_data.get("primer_momento")
                if isinstance(momento, dict):
                    actividades = momento.get("actividades", [])
                    if isinstance(actividades, list):
                        for activity in actividades:
                            calificacion = activity.get("calificacion", "").upper().strip()
                            if calificacion in self.GRADE_MAP:
                                total_points += self.GRADE_MAP[calificacion]
                                count += 1
            
            if count > 0:
                subject_averages[area_name] = round(total_points / count, 2)

        return subject_averages

    def _get_cedulas_for_section(self, grado: int | str, seccion: str) -> list[str]:
        """
        Helper to get all cedulas for students in a specific grade/section.
        Queries the '2025-2026' collection first.
        """
        self.connect()
        if self._db is None:
            return []
        try:
            students_collection = self._db.get_collection("2025-2026")
            query = {"estudiante_grado": grado, "estudiante_seccion": seccion}
            cedulas = students_collection.distinct("estudiante_cedula", query)
            logger.info(f"Found {len(cedulas)} students in section {grado}-{seccion}")
            return cedulas
        except Exception as e:
            logger.exception(
                f"Error fetching cedulas for section {grado}-{seccion}: {e}"
            )
            return []

    def get_section_average(self, grado: int | str, seccion: str) -> float:
        """
        Calculate the average of all students in a specific section.
        """
        cedulas = self._get_cedulas_for_section(grado, seccion)
        if not cedulas:
            return 0.0
        self.connect()
        try:
            grade_int = int(grado) if isinstance(grado, str) and str(grado).isdigit() else 0
            is_high_school = grade_int > 8
            collection = self._get_grades_collection(grade_int)

            cursor = collection.find({"estudiante_cedula": {"$in": cedulas}})
            section_averages = []
            count = 0
            for student_grades in cursor:
                count += 1
                avg = self.calculate_average(student_grades, is_high_school=is_high_school)
                if avg > 0:
                    section_averages.append(avg)
            if not section_averages:
                return 0.0
            return round(sum(section_averages) / len(section_averages), 2)
        except Exception as e:
            logger.exception(f"Error calculating section average: {e}")
            return 0.0

    def get_section_averages_by_area(
        self, grado: int | str, seccion: str
    ) -> dict[str, float]:
        """
        Calculate the average grade for each area across the entire section.
        Returns { "Matemática": 4.5, "Lenguaje": 3.8, ... }
        """
        cedulas = self._get_cedulas_for_section(grado, seccion)
        if not cedulas:
            return {}
        self.connect()
        try:
            grade_int = int(grado) if isinstance(grado, str) and str(grado).isdigit() else 0
            is_high_school = grade_int >= 8
            collection = self._get_grades_collection(grade_int)

            cursor = collection.find({"estudiante_cedula": {"$in": cedulas}})
            area_totals = {}
            for student_grades in cursor:
                areas = student_grades.get("areas_de_formacion", {})
                for area_name, area_data in areas.items():
                    if not isinstance(area_data, dict):
                        continue
                    s_total = 0
                    s_count = 0

                    if is_high_school:
                        for lapso_key in ["lapso_1", "lapso_2", "lapso_3"]:
                            lapso_data = area_data.get(lapso_key)
                            if isinstance(lapso_data, dict):
                                actividades = lapso_data.get("actividades", [])
                                if isinstance(actividades, list):
                                    for act in actividades:
                                        calificacion = act.get("calificacion")
                                        if isinstance(calificacion, (int, float)):
                                            s_total += calificacion
                                            s_count += 1
                                        elif isinstance(calificacion, str) and calificacion.isdigit():
                                            s_total += float(calificacion)
                                            s_count += 1
                    else: # Primary/Initial
                        momento = area_data.get("primer_momento")
                        if isinstance(momento, dict):
                            actividades = momento.get("actividades", [])
                            if isinstance(actividades, list):
                                for act in actividades:
                                    grade = act.get("calificacion", "").upper().strip()
                                    if grade in self.GRADE_MAP:
                                        s_total += self.GRADE_MAP[grade]
                                        s_count += 1

                    if s_count > 0:
                        student_area_avg = s_total / s_count
                        if area_name not in area_totals:
                            area_totals[area_name] = [0.0, 0]
                        area_totals[area_name][0] += student_area_avg
                        area_totals[area_name][1] += 1
            result = {}
            for area, (total, count) in area_totals.items():
                result[area] = round(total / count, 2) if count > 0 else 0.0
            return result
        except Exception as e:
            logger.exception(f"Error calculating section averages by area: {e}")
            return {}
        