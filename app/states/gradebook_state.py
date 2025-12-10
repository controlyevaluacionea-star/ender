import reflex as rx
from app.states.auth_state import AuthState
from app.models import Subject, Activity, Grade


class GradebookState(rx.State):
    """
    Estado para gestionar la lógica del libro de calificaciones (Gradebook).
    """
    subjects: list[Subject] = []

    @rx.cached_var
    def teacher_id(self) -> int | None:
        """Obtiene el ID del docente autenticado."""
        if self.token_is_valid and AuthState.user:
            return AuthState.user.get("id")
        return None

    def load_subjects(self):
        """Carga las asignaturas para el docente actual desde la base de datos."""
        if self.teacher_id:
            with rx.session() as session:
                self.subjects = session.exec(
                    Subject.select().where(Subject.teacher_id == self.teacher_id)
                ).all()