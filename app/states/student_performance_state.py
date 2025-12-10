import reflex as rx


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
    def set_students(self, students: list[dict]):
        pass

    @rx.event
    def set_current_student_index(self, index: int):
        pass

    @rx.event
    def set_section_averages_by_area(self, averages: dict):
        pass

    @rx.event
    def reset_state(self):
        """Resets the state to its initial values."""
        self.students = []
        self.current_student_index = 0
        self.section_averages_by_area = {}
        self.is_loading = False
        self.is_initialized = False
        self.selected_grade = ""
        self.selected_section = ""

    students: list[dict] = []
    current_student_index: int = 0
    section_averages_by_area: dict[str, float] = {}
    is_loading: bool = False
    is_initialized: bool = False
    selected_grade: str = ""
    selected_section: str = ""

    @rx.var
    def current_student(self) -> dict:
        """Get the currently selected student object."""
        if 0 <= self.current_student_index < len(self.students):
            return self.students[self.current_student_index]
        return {}

    @rx.var
    def current_average(self) -> float:
        """Calculates the overall average for the current student."""
        student = self.current_student
        if not student:
            return 0.0
        
        averages = student.get("averages", {})
        numeric_scores = [v for v in averages.values() if isinstance(v, (int, float))]
        
        if not numeric_scores:
            return 0.0
            
        return round(sum(numeric_scores) / len(numeric_scores), 2)

    @rx.var
    def is_high_school(self) -> bool:
        """Check if the selected grade is high school."""
        return "Año" in self.selected_grade

    @rx.var
    def student_level(self) -> str:
        """Determines the educational level."""
        return "Secundaria" if self.is_high_school else "Primaria"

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
        return f"Grado: {self.selected_grade} | Sección: {self.selected_section} | Cédula: {student.get('estudiante_cedula')}"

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
                    break
        except Exception as e:
            print(f"Error selecting student: {e}")

    @rx.var
    def bar_chart_data(self) -> list[dict]:
        if not self.current_student:
            return []
        
        student_averages = self.current_student.get("averages", {})
        section_averages = self.section_averages_by_area
        
        data = []
        
        # Usar las materias del promedio de la sección como base para el gráfico
        for subject, section_avg in section_averages.items():
            student_score = student_averages.get(subject, 0)
            # Asegurarse de que los puntajes sean numéricos
            student_score_numeric = student_score if isinstance(student_score, (int, float)) else 0
            section_avg_numeric = section_avg if isinstance(section_avg, (int, float)) else 0
            
            data.append({
                "name": subject,
                "Estudiante": student_score_numeric,
                "Sección": section_avg_numeric,
            })
            
        return data

    @rx.var
    def detailed_grades(self) -> list[GradeDict]:
        """
        Prepara los promedios por materia para la tabla de detalles.
        """
        data = []
        if not self.current_student:
            return []

        student_averages = self.current_student.get("averages", {})
        for subject, score in student_averages.items():
            score_val = score if isinstance(score, (int, float)) else 0
            data.append({
                "area": subject,
                "activity": "Promedio Momento 1",
                "grade": str(score) if score != "N/A" else "-",
                "score": score_val,
            })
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
        data = []
        if self.is_high_school or not self.current_student:
            return []

        student_averages = self.current_student.get("averages", {})
        for subject, literal in student_averages.items():
            data.append({"name": subject, "literal": str(literal) if literal != "N/A" else "-"})
        return data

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
            # Explicitly call load_current_student_grades as a generator
            async for event in self.load_current_student_grades():
                yield event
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
        yield StudentPerformanceState.load_student_data

    @rx.event
    async def set_section_filter(self, value: str):
        """Set section filter."""
        self.selected_section = value
        yield
        yield StudentPerformanceState.load_student_data

    @rx.event
    async def load_current_student_grades(self):
        """Fetch grades and stats for the current student."""
        if not self.students or self.current_student_index < 0:
            return
        student = self.students[self.current_student_index]
        cedula = student.get("estudiante_cedula")
        grado = student.get("estudiante_grado")
        seccion = student.get("estudiante_seccion")
        is_high_school_student = False
        try:
            if grado is not None:
                is_high_school_student = int(grado) >= 8
        except (ValueError, TypeError):
            pass

        logger.info(f"Loading grades for {cedula} (Grado: {grado}, Seccion: {seccion}, High School: {is_high_school_student})")
        if cedula:
            service = MongoService()
            self.student_grades_data = service.get_student_grades(cedula, grade=grado)
            self.current_average = service.calculate_average(self.student_grades_data, is_high_school=is_high_school_student)
            self.subject_averages = service.calculate_student_subject_averages(self.student_grades_data, is_high_school=is_high_school_student)
            if grado and seccion:
                self.section_average = service.get_section_average(grado, seccion)
                self.section_averages_by_area = service.get_section_averages_by_area(
                    grado, seccion
                )
            else:
                self.section_average = 0.0
                self.section_averages_by_area = {}
        else:
            self.student_grades_data = {}
            self.current_average = 0.0
            self.section_average = 0.0
            self.section_averages_by_area = {}
            self.subject_averages = {}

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