import reflex as rx
import logging
from app.pages.performance.mongo_service import MongoService
from app.pages.performance.constants import (
    GRADE_SUBJECTS,
    SUBJECT_MAPPING,
    SUBJECT_NAMES,
    normalize_string,
)

logger = logging.getLogger(__name__)

# Define a type for the grade dictionary to help Reflex infer types
GradeDict = dict[str, str | float]


class StudentPerformanceState(rx.State):
    @rx.event
    def set_student_name(self, name: str):
        pass

    @rx.event
    def set_grade_level(self, grade: str):
        pass

    @rx.event
    def set_section(self, section: str):
        pass

    @rx.event
    def set_chart_data(self, data: list):
        pass

    @rx.event
    def set_student_averages(self, averages: dict):
        pass

    @rx.event
    def set_section_averages(self, averages: dict):
        pass
    students: list[dict] = []
    current_student_index: int = 0
    student_grades_data: dict = {}
    current_average: float = 0.0
    section_average: float = 0.0
    section_averages_by_area: dict[str, float] = {}
    is_loading: bool = False
    is_initialized: bool = False
    available_grades: list[int] = []
    available_sections: list[str] = []
    selected_grade: str = ""
    selected_section: str = ""

    @rx.var
    def current_student(self) -> dict:
        """Get the currently selected student object."""
        if 0 <= self.current_student_index < len(self.students):
            return self.students[self.current_student_index]
        return {}

    @rx.var
    def is_high_school(self) -> bool:
        """Check if student is in grade 9 or higher."""
        if not self.current_student:
            return False
        try:
            g_val = self.current_student.get("estudiante_grado", 0)
            if isinstance(g_val, str) and (not g_val.isdigit()):
                return False
            g = int(g_val)
            return g >= 9
        except (ValueError, TypeError) as e:
            logger.exception(f"Error checking high school status: {e}")
            return False

    @rx.var
    def student_level(self) -> str:
        """Get the student's level (Inicial or Primaria)."""
        if not self.current_student:
            return ""
        try:
            g_val = self.current_student.get("estudiante_grado", 0)
            if str(g_val) in ["0", "1", "2", "Inicial"] or (isinstance(g_val, int) and g_val <= 2):
                return "Inicial"
            return "Primaria"
        except (ValueError, TypeError):
            return "Primaria"

    @rx.var
    def average_literal(self) -> str:
        """Convert numeric average back to literal for primary/initial."""
        val = self.current_average
        if val >= 4.5:
            return "A"
        elif val >= 3.5:
            return "B"
        elif val >= 2.5:
            return "C"
        elif val >= 1.5:
            return "D"
        elif val > 0:
            return "E"
        return "-"

    @rx.var
    def total_students(self) -> int:
        return len(self.students)

    @rx.var
    def has_students(self) -> bool:
        return len(self.students) > 0

    @rx.var
    def student_name(self) -> str:
        student = self.current_student
        if not student:
            return "No Student Selected"
        return f"{student.get('estudiante_nombres', '')} {student.get('estudiante_apellidos', '')}"

    @rx.var
    def student_info_str(self) -> str:
        student = self.current_student
        if not student:
            return ""
        return f"Grado: {student.get('estudiante_grado')} | Sección: {student.get('estudiante_seccion')} | Cédula: {student.get('estudiante_cedula')}"

    @rx.var
    def student_photo_url(self) -> str:
        """Generate a consistent avatar URL for the student using DiceBear."""
        if not self.current_student:
            return ""
        seed = self.current_student.get("estudiante_cedula", "default")
        genero = self.current_student.get("estudiante_genero", "male")

        sex = "male"
        if genero and genero.lower().startswith("f"):
            sex = "female"

        return f"https://api.dicebear.com/9.x/adventurer/svg?seed={seed}&sex={sex}"

    @rx.var
    def student_select_options(self) -> list[str]:
        """Options for the student selector dropdown."""
        return [
            f"{s.get('estudiante_nombres')} {s.get('estudiante_apellidos')} ({s.get('estudiante_cedula')})"
            for s in self.students
        ]

    @rx.event
    def select_student_by_option(self, option: str):
        """Handle selection from dropdown."""
        if not option:
            return
        try:
            cedula = option.split("(")[-1].replace(")", "")
            for i, s in enumerate(self.students):
                if s.get("estudiante_cedula") == cedula:
                    self.current_student_index = i
                    return StudentPerformanceState.load_current_student_grades
        except Exception as e:
            logger.exception(f"Error selecting student: {e}")

    @rx.var
    def bar_chart_data(self) -> list[dict]:
        """
        Prepare data for the comparative bar chart (Student vs Section).
        Uses abbreviation for labels and predefined order from constants.
        Includes ALL subjects defined for the grade, filling 0 if no grade.
        """
        if not self.students or self.current_student_index < 0:
            return []
        current_student = self.students[self.current_student_index]
        grade_raw = str(current_student.get("estudiante_grado", ""))
        target_subjects = GRADE_SUBJECTS.get(grade_raw, [])

        is_high_school_student = self.is_high_school # Use the property
        student_grades_map = {}
        areas_dict = self.student_grades_data.get("areas_de_formacion", {})
        grade_map = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}
        for db_name, area_data in areas_dict.items():
            norm_name = normalize_string(db_name)
            abbr = SUBJECT_MAPPING.get(norm_name)
            if abbr and isinstance(area_data, dict):
                s_total = 0
                s_count = 0

                if is_high_school_student:
                    for lapso_key in ["lapso_1", "lapso_2", "lapso_3"]:
                        lapso_data = area_data.get(lapso_key)
                        if isinstance(lapso_data, dict):
                            actividades = lapso_data.get("actividades", [])
                            if isinstance(actividades, list):
                                for activity in actividades:
                                    calificacion = activity.get("calificacion")
                                    if isinstance(calificacion, (int, float)):
                                        s_total += float(calificacion)
                                        s_count += 1
                                    elif isinstance(calificacion, str):
                                        try:
                                            val = float(calificacion)
                                            s_total += val
                                            s_count += 1
                                        except Exception:
                                            # No es un número válido (p.ej. 'A', 'B', etc.)
                                            pass
                else: # Primary/Initial
                    momento = area_data.get("primer_momento")
                    if isinstance(momento, dict):
                        actividades = momento.get("actividades", [])
                        if isinstance(actividades, list):
                            for act in actividades:
                                g = act.get("calificacion", "").upper().strip()
                                if g in grade_map:
                                    s_total += grade_map[g]
                                    s_count += 1
                if s_count > 0:
                    student_grades_map[abbr] = round(s_total / s_count, 2)

        section_averages_map = {}
        for db_name, avg in self.section_averages_by_area.items():
            norm_name = normalize_string(db_name)
            abbr = SUBJECT_MAPPING.get(norm_name)
            if abbr:
                section_averages_map[abbr] = avg

        data = []
        if is_high_school_student and target_subjects:
            for abbr in target_subjects:
                full_name = SUBJECT_NAMES.get(abbr, abbr)
                student_val = student_grades_map.get(abbr, 0.0)
                section_val = section_averages_map.get(abbr, 0.0)
                data.append(
                    {
                        "name": abbr,
                        "full_name": full_name,
                        "Estudiante": float(student_val),
                        "Sección": float(section_val),
                    }
                )
        else: # Fallback for primary/initial or if GRADE_SUBJECTS is empty
            for area_abbr, student_avg in student_grades_map.items():
                full_name = SUBJECT_NAMES.get(area_abbr, area_abbr)
                section_avg = section_averages_map.get(area_abbr, 0.0)
                data.append(
                    {
                        "name": area_abbr,
                        "full_name": full_name,
                        "Estudiante": float(student_avg),
                        "Sección": float(section_avg),
                    }
                )
            data.sort(key=lambda x: x["Estudiante"], reverse=True)
            data = data[:8] # Limit to top 8 for readability if no specific order

        return data

    @rx.var
    def area_averages_for_table(self) -> list[GradeDict]:
        """
        Calculate average grade for each subject area for the table view.
        Structure: [{'area': 'MAT', 'activity': 'Promedio', 'grade': '15', 'score': 15.0}]
        """
        data = []
        grade_map = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}
        areas = self.student_grades_data.get("areas_de_formacion", {})
        is_high_school_student = self.is_high_school

        def get_area_sort_key(item):
            try:
                name = normalize_string(item[0])
                abbr = SUBJECT_MAPPING.get(name, "")
                if not abbr: return 999
                if self.students and self.current_student_index >= 0:
                    grade_raw = str(self.current_student.get("estudiante_grado", ""))
                    order_list = GRADE_SUBJECTS.get(grade_raw, [])
                    if abbr in order_list: return order_list.index(abbr)
                return 999
            except (IndexError, TypeError): return 999

        sorted_areas = sorted(areas.items(), key=get_area_sort_key) if areas else []

        for area_name, area_data in sorted_areas:
            if not isinstance(area_data, dict): continue
            norm_name = normalize_string(area_name)
            abbr = SUBJECT_MAPPING.get(norm_name, area_name)
            s_total, s_count = 0, 0

            if is_high_school_student:
                for lapso_key in ["lapso_1", "lapso_2", "lapso_3"]:
                    lapso_data = area_data.get(lapso_key, {})
                    for act in lapso_data.get("actividades", []):
                        cal = act.get("calificacion")
                        if isinstance(cal, (int, float)):
                            s_total += float(cal)
                            s_count += 1
                        elif isinstance(cal, str):
                            try:
                                val = float(cal)
                                s_total += val
                                s_count += 1
                            except Exception:
                                pass
                if s_count > 0:
                    avg_score = round(s_total / s_count, 2)
                    data.append({"area": abbr, "activity": "Promedio Final", "grade": str(int(avg_score)), "score": avg_score})
            else:  # Primary/Initial
                momento = area_data.get("primer_momento", {})
                for act in momento.get("actividades", []):
                    g = act.get("calificacion", "").upper().strip()
                    if g in grade_map:
                        s_total += grade_map[g]
                        s_count += 1
                if s_count > 0:
                    avg_score = s_total / s_count
                    lit = "E"
                    if avg_score >= 4.5: lit = "A"
                    elif avg_score >= 3.5: lit = "B"
                    elif avg_score >= 2.5: lit = "C"
                    elif avg_score >= 1.5: lit = "D"
                    data.append({"area": abbr, "activity": "Promedio Final", "grade": lit, "score": round(avg_score, 2)})

        return data

    @rx.var
    def detailed_grades(self) -> list[GradeDict]:
        """
        Flatten grades for the detailed table.
        Structure: [{'area': 'MAT', 'activity': 'Exam', 'grade': 'A', 'score': 5}, ...]
        """
        data = []
        grade_map = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}
        areas = self.student_grades_data.get("areas_de_formacion", {})
        is_high_school_student = self.is_high_school # Use the property

        def get_area_sort_key(item):
            try:
                name = normalize_string(item[0])
                abbr = SUBJECT_MAPPING.get(name, "")
                if not abbr:
                    return 999
                if self.students and self.current_student_index >= 0:
                    current_student = self.students[self.current_student_index]
                    grade_raw = str(current_student.get("estudiante_grado", ""))
                    order_list = GRADE_SUBJECTS.get(grade_raw, [])
                    if abbr in order_list:
                        return order_list.index(abbr)
                return 999
            except (IndexError, TypeError):
                return 999 # Return a default value if student data is not ready

        sorted_areas = sorted(areas.items(), key=get_area_sort_key) if areas else []
        for area_name, area_data in sorted_areas:
            if not isinstance(area_data, dict):
                continue
            norm_name = normalize_string(area_name)
            abbr = SUBJECT_MAPPING.get(norm_name, area_name)

            if is_high_school_student:
                for lapso_key in ["lapso_1", "lapso_2", "lapso_3"]:
                    lapso_data = area_data.get(lapso_key)
                    if isinstance(lapso_data, dict):
                        actividades = lapso_data.get("actividades", [])
                        if isinstance(actividades, list):
                            for act in actividades:
                                            grade_val = act.get("calificacion")
                                            desc = act.get("descripcion", act.get("nombre", "Sin descripción"))
                                            if isinstance(grade_val, (int, float)):
                                                data.append(
                                                    {
                                                        "area": abbr,
                                                        "activity": desc,
                                                        "grade": str(int(grade_val)),
                                                        "score": float(grade_val),
                                                    }
                                                )
                                            elif isinstance(grade_val, str):
                                                try:
                                                    f = float(grade_val)
                                                    data.append(
                                                        {
                                                            "area": abbr,
                                                            "activity": desc,
                                                            "grade": str(int(f)),
                                                            "score": float(f),
                                                        }
                                                    )
                                                except Exception:
                                                    # No es numérico, ignorar para la gráfica
                                                    pass
            else: # Primary/Initial
                momento = area_data.get("primer_momento")
                if isinstance(momento, dict):
                    actividades = momento.get("actividades", [])
                    if isinstance(actividades, list):
                        for act in actividades:
                            grade = act.get("calificacion", "").upper().strip()
                            score = grade_map.get(grade, 0)
                            desc = act.get(
                                "descripcion", act.get("nombre", "Sin descripción")
                            )
                            data.append(
                                {
                                    "area": abbr,
                                    "activity": desc,
                                    "grade": grade or "-",
                                    "score": score,
                                }
                            )
        return data

    @rx.var
    def area_chart_data(self) -> list[dict]:
        """
        Data for the area chart showing performance trends/profile.
        Uses the same logic as bar chart but formatted for a single series trend.
        """
        return [
            {"name": item["name"], "Puntaje": item["Estudiante"]}
            for item in self.bar_chart_data
        ]

    @rx.var
    def primary_literals_data(self) -> list[dict]:
        """
        Get data for primary/initial view (Literals only).
        Returns list of {name: str, literal: str, score: int}
        """
        from app.pages.performance.constants import SUBJECTS_PRIMARY, SUBJECTS_INITIAL

        data = []
        is_initial = False
        try:
            g_val = self.current_student.get("estudiante_grado", 0)
            if str(g_val) in ["0", "1", "2", "Inicial"] or (isinstance(g_val, int) and g_val <= 2):
                is_initial = True
        except Exception as e:
            logger.exception(f"Error determining if student is in initial grade: {e}")
            pass
        target_subjects = SUBJECTS_INITIAL if is_initial else SUBJECTS_PRIMARY
        areas_dict = self.student_grades_data.get("areas_de_formacion", {})
        grade_map = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}
        found_grades = {}
        for area_name, area_data in areas_dict.items():
            if not isinstance(area_data, dict):
                continue
            s_total = 0
            s_count = 0
            momento = area_data.get("primer_momento")
            if isinstance(momento, dict):
                actividades = momento.get("actividades", [])
                if isinstance(actividades, list):
                    for act in actividades:
                        g = act.get("calificacion", "").upper().strip()
                        if g in grade_map:
                            s_total += grade_map[g]
                            s_count += 1
            if s_count > 0:
                avg = s_total / s_count
                lit = "E"
                if avg >= 4.5:
                    lit = "A"
                elif avg >= 3.5:
                    lit = "B"
                elif avg >= 2.5:
                    lit = "C"
                elif avg >= 1.5:
                    lit = "D"
                norm_key = normalize_string(area_name)
                found_grades[norm_key] = lit
        for subject in target_subjects:
            norm_subj = normalize_string(subject)
            literal = "-"
            if norm_subj in found_grades:
                literal = found_grades[norm_subj]
            else:
                for k, v in found_grades.items():
                    if k in norm_subj or norm_subj in k:
                        literal = v
                        break
            data.append({"name": subject, "literal": literal})
        return data

    @rx.event
    async def load_student_data(self):
        """Load students based on current filters."""
        self.is_loading = True
        yield
        service = MongoService()
        self.available_grades = service.get_grades()
        grado_val = None
        if self.selected_grade and str(self.selected_grade) != "Todos":
            try:
                val_str = str(self.selected_grade).strip()
                if val_str:
                    grado_val = int(val_str)
            except (ValueError, TypeError) as e:
                logger.exception(
                    f"Invalid grade value for conversion: {self.selected_grade}. Error: {e}"
                )
                grado_val = None
        seccion_val = (
            self.selected_section
            if self.selected_section and self.selected_section != "Todas"
            else None
        )
        logger.info(
            f"Loading students with filters - Grade: {grado_val}, Section: {seccion_val}"
        )
        if grado_val is not None:
            self.available_sections = service.get_sections(grado=grado_val)
        else:
            self.available_sections = []
        self.students = service.get_students(grado=grado_val, seccion=seccion_val)
        logger.info(f"Loaded {len(self.students)} students")
        if self.students:
            self.current_student_index = 0
            # Chain the next event to load the first student's grades.
            yield StudentPerformanceState.load_current_student_grades
        else:
            self.current_student_index = -1
            self.student_grades_data = {}
            self.current_average = 0.0
            self.section_average = 0.0
            self.section_averages_by_area = {}
            # Clear available sections if no grade is selected or no students found
            if not self.selected_grade or self.selected_grade == "Todos":
                self.available_sections = []
            else:
                self.available_sections = service.get_sections(grado=grado_val)
            self.current_average = 0.0
            self.section_average = 0.0
            self.section_averages_by_area = {}
        self.is_initialized = True
        self.is_loading = False

    @rx.event
    async def set_grade_filter(self, value: str):
        """Set grade filter and reset section."""
        self.selected_grade = value
        self.selected_section = ""
        yield
        async for event in self.load_student_data():
            yield event

    @rx.event
    async def set_section_filter(self, value: str):
        """Set section filter."""
        self.selected_section = value
        yield
        async for event in self.load_student_data():
            yield event

    @rx.event
    async def load_current_student_grades(self):
        """Fetch grades and stats for the current student."""
        if not self.students or self.current_student_index < 0:
            return
        student = self.students[self.current_student_index]
        cedula = student.get("estudiante_cedula")
        grado = student.get("estudiante_grado")
        seccion = student.get("estudiante_seccion")
        logger.info(f"Loading grades for {cedula} (Grado: {grado}, Seccion: {seccion})")
        if cedula:
            is_high_school_student = self.is_high_school
            service = MongoService()
            self.student_grades_data = service.get_student_grades(cedula, grade=grado)
            try:
                logging.info(f"[StudentPerformance] Loaded grades for {cedula}: is_high_school={is_high_school_student} grade={grado}")
                areas = self.student_grades_data.get("areas_de_formacion") if isinstance(self.student_grades_data, dict) else None
                if areas is None:
                    logging.info(f"[StudentPerformance] No 'areas_de_formacion' present in student_grades_data: {self.student_grades_data}")
                else:
                    logging.info(f"[StudentPerformance] areas_de_formacion keys: {list(areas.keys())}")
            except Exception as e:
                logging.exception(f"[StudentPerformance] Error logging student_grades_data: {e}")
            self.current_average = service.calculate_average(self.student_grades_data, is_high_school=is_high_school_student)
            if grado and seccion:
                self.section_average = service.get_section_average(grado, seccion)
                self.section_averages_by_area = service.get_section_averages_by_area(grado, seccion)
            else:
                self.section_average = 0.0
                self.section_averages_by_area = {}
        else:
            self.student_grades_data = {}
            self.current_average = 0.0
            self.section_average = 0.0
            self.section_averages_by_area = {}

    @rx.event
    def next_student(self):
        """Move to the next student."""
        if self.students and self.current_student_index < len(self.students) - 1:
            self.current_student_index += 1
            return StudentPerformanceState.load_current_student_grades

    @rx.event
    def prev_student(self):
        """Move to the previous student."""
        if self.students and self.current_student_index > 0:
            self.current_student_index -= 1
            return StudentPerformanceState.load_current_student_grades

def stat_card(
    label: str,
    value: str,
    icon_name: str,
    subtext: str = "",
    trend_color: str = "text-gray-400",
) -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.div(
                rx.icon(icon_name, class_name="h-6 w-6 text-blue-600"),
                class_name="p-3 bg-blue-50 rounded-lg",
            ),
            rx.el.div(
                rx.el.p(label, class_name="text-sm font-medium text-gray-500"),
                rx.el.h3(value, class_name="text-2xl font-bold text-gray-900 mt-1"),
            ),
            class_name="flex items-start gap-4",
        ),
        rx.cond(
            subtext != "",
            rx.el.div(
                rx.el.span(
                    subtext, class_name=f"text-xs font-medium {trend_color} mt-4 block"
                )
            ),
        ),
        class_name="bg-white p-6 rounded-xl border border-gray-100 shadow-sm hover:shadow-md transition-shadow",
    )


def grades_bar_chart() -> rx.Component:
    return rx.el.div(
        rx.el.h3(
            "Comparativa: Estudiante vs Sección",
            class_name="text-lg font-semibold mb-4",
        ),
        rx.cond(
            StudentPerformanceState.bar_chart_data.length() > 0,
            rx.recharts.bar_chart(
                rx.recharts.cartesian_grid(
                    horizontal=True, vertical=False, class_name="opacity-25"
                ),
                rx.recharts.graphing_tooltip(
                    separator=" : ",
                    content_style={
                        "backgroundColor": "white",
                        "borderRadius": "8px",
                        "border": "1px solid #e5e7eb",
                        "boxShadow": "0 4px 6px -1px rgb(0 0 0 / 0.1)",
                    },
                ),
                rx.recharts.x_axis(
                    data_key="name",
                    interval="preserveStartEnd",
                    tick={"fontSize": 12, "fill": "#6B7280"},
                    angle=-45,
                    text_anchor="end",
                    height=100,
                    tick_line=False,
                ),
                rx.recharts.y_axis(
                    domain=rx.cond(StudentPerformanceState.is_high_school, [0, 20], [0, 6]),
                    tick_count=rx.cond(StudentPerformanceState.is_high_school, 5, 7),
                    tick_line=False,
                    axis_line=False,
                    tick={"fontSize": 12, "fill": "#9CA3AF"},
                ),
                rx.recharts.bar(
                    data_key="Estudiante",
                    fill=rx.color("blue", 9),
                    radius=[4, 4, 0, 0],
                    bar_size=40,
                ),
                rx.recharts.bar(
                    data_key="Sección",
                    fill=rx.color("gray", 3),
                    radius=[4, 4, 0, 0],
                    bar_size=40,
                ),
                data=StudentPerformanceState.bar_chart_data,
                width="100%",
                height=400,
                margin={"bottom": 20, "left": -20, "top": 20, "right": 20},
            ),
            rx.el.div(
                rx.el.p(
                    "No hay datos suficientes para mostrar la gráfica",
                    class_name="text-gray-400 text-sm text-center italic",
                ),
                class_name="h-[350px] flex items-center justify-center",
            ),
        ),
        rx.el.div(
            rx.el.div(
                rx.el.div(
                    class_name="w-3 h-3 rounded-full",
                    style={"backgroundColor": rx.color("blue", 9)},
                ),
                rx.el.span("Estudiante", class_name="text-sm text-gray-600"),
                class_name="flex items-center gap-2",
            ),
            rx.el.div(
                rx.el.div(
                    class_name="w-3 h-3 rounded-full",
                    style={"backgroundColor": rx.color("gray", 3)},
                ),
                rx.el.span("Sección", class_name="text-sm text-gray-600"),
                class_name="flex items-center gap-2",
            ),
            class_name="flex gap-4 justify-center mt-4",
        ),
        class_name="bg-white p-6 rounded-xl border border-gray-100 shadow-sm",
    )


def grades_area_chart() -> rx.Component:
    return rx.el.div(
        rx.el.h3("Perfil de Rendimiento", class_name="text-lg font-semibold mb-4"),
        rx.cond(
            StudentPerformanceState.area_chart_data.length() > 0,
            rx.recharts.area_chart(
                rx.recharts.cartesian_grid(
                    horizontal=True, vertical=False, class_name="opacity-25"
                ),
                rx.recharts.graphing_tooltip(
                    label_style={"color": "gray"},
                    content_style={
                        "backgroundColor": "white",
                        "borderRadius": "8px",
                        "border": "1px solid #e5e7eb",
                        "boxShadow": "0 4px 6px -1px rgb(0 0 0 / 0.1)",
                    },
                ),
                rx.recharts.x_axis(
                    data_key="name",
                    type_="category",
                    hide=True,
                    interval="preserveStartEnd",
                ),
                rx.recharts.y_axis(domain=rx.cond(StudentPerformanceState.is_high_school, [0, 20], [0, 6]), hide=True),
                rx.recharts.area(
                    data_key="Puntaje",
                    stroke=rx.color("purple", 9),
                    fill=rx.color("purple", 4),
                    type_="monotone",
                    stroke_width=3,
                    fill_opacity=0.3,
                ),
                data=StudentPerformanceState.area_chart_data,
                width="100%",
                height=350,
                margin={"left": 0, "right": 0},
            ),
            rx.el.div(
                rx.el.p(
                    "No hay datos de perfil disponibles",
                    class_name="text-gray-400 text-sm text-center italic",
                ),
                class_name="h-[350px] flex items-center justify-center",
            ),
        ),
        class_name="bg-white p-6 rounded-xl border border-gray-100 shadow-sm",
    )


def grades_table_row(item: dict) -> rx.Component:
    return rx.el.tr(
        rx.el.td(
            rx.el.span(item["area"], class_name="font-medium"),
            class_name="px-4 py-3 text-sm text-gray-900",
        ),
        rx.el.td(item["activity"], class_name="px-4 py-3 text-sm text-gray-500"),
        rx.el.td(
            rx.cond(
                StudentPerformanceState.is_high_school,
                rx.el.span(
                    item["grade"],
                    class_name=rx.cond(
                        item["score"].to(float) >= 15,  # Good
                        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800",
                        rx.cond(
                            item["score"].to(float) >= 10,  # Acceptable
                            "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800",
                            "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800",  # Failing
                        ),
                    ),
                ),
                rx.el.span(
                    item["grade"],
                    class_name=rx.cond(
                        item["grade"] == "A", "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800",
                        rx.cond(item["grade"] == "B", "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800",
                        rx.cond(item["grade"] == "C", "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800",
                        rx.cond(item["grade"] == "D", "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-orange-100 text-orange-800",
                        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800", # For E and '-'
                    ))))
                ),
            ),
            class_name="px-4 py-3", # type: ignore
        ),
        rx.el.td(item["score"], class_name="px-4 py-3 text-sm text-gray-500"),
        class_name="border-b border-gray-50 last:border-none hover:bg-gray-50 transition-colors",
    )


def detailed_grades_table() -> rx.Component:
    return rx.el.div(
        rx.el.h3(
            "Detalle de Calificaciones",
            class_name="text-lg font-semibold mb-4 px-6 pt-6",
        ),
        rx.el.div(
            rx.el.table(
                rx.el.thead(
                    rx.el.tr(
                        rx.el.th(
                            "Área de Formación",
                            class_name="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider",
                        ),
                        rx.el.th(
                            "Actividad",
                            class_name="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider",
                        ),
                        rx.el.th(
                            "Calificación",
                            class_name="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider",
                        ),
                        rx.el.th(
                            "Puntaje",
                            class_name="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider",
                        ),
                    ),
                    class_name="bg-gray-50/50",
                ),
                rx.el.tbody(rx.foreach(StudentPerformanceState.area_averages_for_table, grades_table_row)),
                class_name="w-full table-auto",
            ),
            class_name="overflow-x-auto",
        ),
        class_name="bg-white rounded-xl border border-gray-100 shadow-sm overflow-hidden",
    )


def filter_bar() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.div(
                rx.icon("filter", class_name="h-5 w-5 text-blue-600 mr-2"),
                rx.el.h3("Filtros", class_name="font-semibold text-gray-900"),
                class_name="flex items-center mb-2 sm:mb-0 sm:mr-6",
            ),
            rx.el.div(
                rx.el.div(
                    rx.el.label(
                        "Grado",
                        class_name="text-xs font-medium text-gray-500 mb-1 block",
                    ),
                    rx.el.select(
                        rx.el.option("Todos", value=""),
                        rx.foreach(
                            StudentPerformanceState.available_grades,
                            lambda g: rx.el.option(g, value=g.to_string()),
                        ),
                        on_change=StudentPerformanceState.set_grade_filter,
                        value=StudentPerformanceState.selected_grade,
                        class_name="block w-full pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm rounded-lg bg-gray-50",
                    ),
                    class_name="w-full sm:w-40",
                ),
                rx.el.div(
                    rx.el.label(
                        "Sección",
                        class_name="text-xs font-medium text-gray-500 mb-1 block",
                    ),
                    rx.el.select(
                        rx.el.option("Todas", value=""),
                        rx.foreach(
                            StudentPerformanceState.available_sections,
                            lambda s: rx.el.option(s, value=s),
                        ),
                        on_change=StudentPerformanceState.set_section_filter,
                        value=StudentPerformanceState.selected_section,
                        disabled=StudentPerformanceState.selected_grade == "",
                        class_name="block w-full pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm rounded-lg bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed",
                    ),
                    class_name="w-full sm:w-40",
                ),
                class_name="flex flex-row gap-4 w-full sm:w-auto",
            ),
            class_name="flex flex-col sm:flex-row items-start sm:items-center w-full",
        ),
        class_name="bg-white p-4 rounded-xl border border-gray-100 mb-6 shadow-sm",
    )


def navigation_controls() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.button(
                rx.icon("chevron-left", class_name="h-4 w-4"),
                on_click=StudentPerformanceState.prev_student,
                disabled=StudentPerformanceState.current_student_index <= 0,
                class_name="p-2 rounded-lg bg-white border border-gray-200 hover:bg-gray-50 disabled:opacity-50 transition-colors",
            ),
            rx.el.select(
                rx.foreach(
                    StudentPerformanceState.student_select_options,
                    lambda x: rx.el.option(x, value=x),
                ),
                on_change=StudentPerformanceState.select_student_by_option,
                value=rx.cond(
                    StudentPerformanceState.student_select_options.length() > 0,
                    StudentPerformanceState.student_select_options[
                        StudentPerformanceState.current_student_index
                    ],
                    "",
                ),
                class_name="block w-full max-w-xs pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm rounded-md",
            ),
            rx.el.button(
                rx.icon("chevron-right", class_name="h-4 w-4"),
                on_click=StudentPerformanceState.next_student,
                disabled=(
                    StudentPerformanceState.current_student_index
                    >= StudentPerformanceState.total_students - 1
                )
                | (StudentPerformanceState.total_students == 0),
                class_name="p-2 rounded-lg bg-white border border-gray-200 hover:bg-gray-50 disabled:opacity-50 transition-colors",
            ),
            class_name="flex items-center gap-2",
        ),
        rx.el.div(
            rx.el.span(
                rx.el.span(
                    f"Estudiante {StudentPerformanceState.current_student_index + 1} / {StudentPerformanceState.total_students}",
                    class_name="font-semibold",
                ),
                rx.cond(
                    StudentPerformanceState.selected_grade != "",
                    rx.el.span(f" • Grado {StudentPerformanceState.selected_grade}"),
                ),
                rx.cond(
                    StudentPerformanceState.selected_section != "",
                    rx.el.span(f" • Sección {StudentPerformanceState.selected_section}"),
                ),
                class_name="text-sm font-medium text-gray-600 bg-white px-4 py-1.5 rounded-full border border-gray-200 shadow-sm",
            ),
            class_name="hidden md:block",
        ),
        class_name="flex flex-col sm:flex-row items-center justify-between w-full gap-4 bg-gray-50/50 p-4 rounded-xl border border-gray-100 mb-6",
    )


def student_profile() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.image(
                src=StudentPerformanceState.student_photo_url,
                class_name="h-28 w-28 rounded-full bg-gray-100 mb-4 mx-auto object-cover border-4 border-white shadow-md",
            ),
            rx.el.h2(
                StudentPerformanceState.student_name,
                class_name="text-xl font-bold text-gray-900 text-center leading-tight",
            ),
            rx.el.p(
                StudentPerformanceState.student_info_str,
                class_name="text-xs font-medium text-gray-500 text-center mt-2 uppercase tracking-wide",
            ),
            rx.el.div(
                rx.el.button(
                    rx.icon("mail", class_name="h-4 w-4"),
                    class_name="p-2 rounded-full bg-gray-50 text-gray-600 hover:bg-blue-50 hover:text-blue-600 transition-colors",
                ),
                rx.el.button(
                    rx.icon("phone", class_name="h-4 w-4"),
                    class_name="p-2 rounded-full bg-gray-50 text-gray-600 hover:bg-blue-50 hover:text-blue-600 transition-colors",
                ),
                rx.el.button(
                    rx.icon("download", class_name="h-4 w-4"),
                    class_name="p-2 rounded-full bg-gray-50 text-gray-600 hover:bg-blue-50 hover:text-blue-600 transition-colors",
                ),
                class_name="flex gap-3 mt-6 justify-center",
            ),
            class_name="flex flex-col items-center p-8 bg-white rounded-xl border border-gray-100 shadow-sm h-full",
        ),
        class_name="h-full",
    )


def sidebar_item(label: str, icon_name: str, active: bool = False) -> rx.Component:
    return rx.el.div(
        rx.icon(
            icon_name,
            class_name=f"h-5 w-5 {rx.cond(active, 'text-blue-600', 'text-gray-400')}",
        ),
        rx.el.span(
            label,
            class_name=f"font-medium {rx.cond(active, 'text-blue-700', 'text-gray-600')}",
        ),
        class_name=f"flex items-center gap-3 px-3 py-2 rounded-lg cursor-pointer transition-colors {rx.cond(active, 'bg-blue-50', 'hover:bg-gray-50')}",
    )


def sidebar() -> rx.Component:
    return rx.el.aside(
        rx.el.div(
            rx.el.div(
                rx.icon("graduation-cap", class_name="h-8 w-8 text-blue-600"),
                rx.el.h1("EduVision", class_name="text-xl font-bold text-gray-900"),
                class_name="flex items-center gap-3 px-2 mb-8",
            ),
            rx.el.div(
                rx.el.p(
                    "MENU PRINCIPAL",
                    class_name="text-xs font-bold text-gray-400 mb-4 px-2 tracking-wider",
                ),
                rx.el.nav(
                    sidebar_item("Dashboard", "layout-dashboard", True),
                    sidebar_item("Estudiantes", "users"),
                    sidebar_item("Calificaciones", "clipboard-list"),
                    sidebar_item("Reportes", "file-text"),
                    class_name="flex flex-col gap-1",
                ),
                class_name="mb-8",
            ),
            rx.el.div(
                rx.el.p(
                    "ESTADO ACTUAL",
                    class_name="text-xs font-bold text-gray-400 mb-4 px-2 tracking-wider",
                ),
                rx.el.div(
                    rx.el.div(
                        rx.el.p(
                            "Total Estudiantes", class_name="text-xs text-gray-500"
                        ),
                        rx.el.p(
                            StudentPerformanceState.total_students.to_string(),
                            class_name="text-lg font-bold text-gray-900",
                        ),
                    ),
                    class_name="bg-gray-50 p-4 rounded-lg border border-gray-100",
                ),
            ),
            class_name="p-6 h-full overflow-y-auto",
        ),
        class_name="hidden lg:block w-64 h-screen border-r border-gray-200 bg-white sticky top-0 left-0 shrink-0",
    )


def literal_card(item: dict) -> rx.Component:
    return rx.el.div(
        rx.el.h4(
            item["name"],
            class_name="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2 h-8 overflow-hidden",
        ),
        rx.el.div(
            rx.el.span(
                item["literal"],
                class_name=rx.cond(
                    item["literal"] == "A",
                    "text-4xl font-bold text-green-600",
                    rx.cond(
                        item["literal"] == "B",
                        "text-4xl font-bold text-blue-600",
                        rx.cond(
                            item["literal"] == "-",
                            "text-4xl font-bold text-gray-300",
                            "text-4xl font-bold text-yellow-600",
                        ),
                    ),
                ),
            ),
            class_name="flex items-center justify-center h-16 bg-gray-50 rounded-lg border border-gray-100",
        ),
        class_name="bg-white p-4 rounded-xl border border-gray-100 shadow-sm hover:shadow-md transition-all",
    )


def dashboard_primary_view() -> rx.Component:
    return rx.el.div(
        rx.el.div(student_profile(), class_name="col-span-12 lg:col-span-3"),
        rx.el.div(
            rx.el.div(
                stat_card(
                    "Promedio General",
                    StudentPerformanceState.average_literal,
                    "award",
                    "Calificación Global",
                    "text-blue-600",
                ),
                stat_card(
                    "Asistencia",
                    "100%",
                    "calendar-check",
                    "Asistencia Perfecta",
                    "text-green-600",
                ),
                stat_card(
                    "Nivel", StudentPerformanceState.student_level, "book", "Etapa Escolar", "text-purple-600"
                ),
                class_name="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6",
            ),
            rx.el.div(
                rx.foreach(StudentPerformanceState.primary_literals_data, literal_card),
                class_name="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-4 mb-6",
            ),
            rx.el.div(
                rx.el.h3(
                    "Resumen de Actuación (IA)", class_name="text-lg font-semibold mb-3"
                ),
                rx.el.div(
                    rx.el.p(
                        "El resumen de actuación generado por IA aparecerá aquí en la próxima actualización.",
                        class_name="text-gray-600 italic",
                    ),
                    class_name="bg-white p-6 rounded-xl border border-gray-100 shadow-sm",
                ),
            ),
            class_name="col-span-12 lg:col-span-9",
        ),
        class_name="grid grid-cols-12 gap-6",
    )


def dashboard_compact_high_school() -> rx.Component:
    """A compact, single-screen view for High School students."""
    return rx.el.div(
        rx.el.div(student_profile(), class_name="col-span-12 xl:col-span-3 h-full"),
        rx.el.div(
            rx.el.div(
                stat_card(
                    "Promedio",
                    StudentPerformanceState.current_average.to_string(),
                    "award",
                    "",
                    "text-blue-600",
                ),
                stat_card(
                    "Sección",
                    StudentPerformanceState.section_average.to_string(),
                    "users",
                    "",
                    "text-purple-600",
                ),
                stat_card("Ranking", "Top 10", "trending-up", "", "text-green-600"),
                stat_card("Materias", "12", "book-open", "", "text-gray-500"),
                class_name="grid grid-cols-2 lg:grid-cols-4 gap-4",
            ),
            rx.el.div(
                rx.el.div(grades_bar_chart(), class_name="h-full"),
                rx.el.div(grades_area_chart(), class_name="h-full"),
                class_name="grid grid-cols-1 lg:grid-cols-2 gap-4 h-[400px]",
            ),
            detailed_grades_table(),
            class_name="col-span-12 xl:col-span-9 flex flex-col gap-4 h-full",
        ),
        class_name="grid grid-cols-12 gap-4 h-full overflow-hidden",
    )


@rx.page(route="/student-performance", on_load=StudentPerformanceState.load_student_data)
def student_performance() -> rx.Component:
    return rx.el.div(
        rx.cond(
            StudentPerformanceState.is_loading,
            rx.el.div(
                rx.spinner(size="3"),
                class_name="fixed inset-0 bg-white/80 z-50 flex items-center justify-center backdrop-blur-sm",
            ),
        ),
        sidebar(),
        rx.el.main(
            rx.el.div(
                rx.el.div(
                    rx.el.div(
                        rx.el.h1(
                            "Panel de Rendimiento",
                            class_name="text-2xl font-bold text-gray-900",
                        ),
                        rx.el.p(
                            "Visualización detallada del progreso académico",
                            class_name="text-sm text-gray-500 mt-1",
                        ),
                    ),
                    rx.el.button(
                        "Exportar PDF",
                        class_name="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-sm font-medium shadow-sm",
                    ),
                    class_name="flex justify-between items-start mb-6",
                ),
                filter_bar(),
                rx.cond(
                    StudentPerformanceState.has_students,
                    rx.el.div(
                        navigation_controls(),
                        rx.cond(
                            StudentPerformanceState.is_high_school,
                            dashboard_compact_high_school(),
                            dashboard_primary_view(),
                        ),
                        class_name="flex flex-col gap-4 h-full",
                    ),
                    rx.cond(
                        StudentPerformanceState.is_initialized,
                        rx.el.div(
                            rx.icon(
                                "user-x", class_name="h-16 w-16 text-gray-300 mb-4"
                            ),
                            rx.el.h3(
                                "No se encontraron estudiantes",
                                class_name="text-xl font-semibold text-gray-900",
                            ),
                            rx.el.p(
                                "Intenta ajustar los filtros de grado y sección para ver resultados.",
                                class_name="text-gray-500 mt-2",
                            ),
                            class_name="flex flex-col items-center justify-center h-[50vh] bg-white rounded-xl border border-gray-100 shadow-sm",
                        ),
                    ),
                ),
                class_name="max-w-[1800px] mx-auto px-4 sm:px-6 lg:px-8 py-6 h-[calc(100vh-2rem)] flex flex-col",
            ),
            class_name="flex-1 min-h-screen bg-gray-50 overflow-hidden",
        ),
        class_name="flex min-h-screen bg-gray-50 font-['Inter'] overflow-hidden",
    )
