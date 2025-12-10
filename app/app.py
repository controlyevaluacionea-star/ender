from dotenv import load_dotenv
load_dotenv()

import reflex as rx
from app.pages.login_page import login_page
from app.pages.register_page import register_page
from app.pages.teacher_dashboard import teacher_dashboard
from app.pages.coordinator_dashboard import coordinator_dashboard
from app.pages.maestra_dashboard import maestra_dashboard 
from app.pages.boletin_page import boletin_page
#from app.pages.seccion_page import seccion_page
from app.pages.student_performance import student_performance, StudentPerformanceState
from app.states.maestra_state import MaestraState
from app.states.auth_state import AuthState
from app.states.main_state import MainState
from app.components.shared import dashboard_loading
from app.pages.boletin_page import batch_boletin_page



def index() -> rx.Component:
    """Root page acting as a router. Redirects to appropriate dashboard or login."""
    return rx.el.div(dashboard_loading())


app = rx.App(
    theme=rx.theme(appearance="light"),
    head_components=[
        rx.el.link(rel="preconnect", href="https://fonts.googleapis.com"),
        rx.el.link(rel="preconnect", href="https://fonts.gstatic.com", cross_origin=""),
        rx.el.link(
            href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;500;600;700&display=swap",
            rel="stylesheet",
        ),
    ],
)
app.add_page(login_page, route="/login", title="Ingresar | Ender Ávila")
app.add_page(register_page, route="/register", title="Registrarse | Ender Ávila")
app.add_page(batch_boletin_page, route="/boletines-lote")
app.add_page(
    teacher_dashboard,
    route="/dashboard/teacher",
    on_load=[AuthState.check_auth, MainState.load_dashboard_data],
    title="Panel de Docente | Ender Ávila",
)
app.add_page(
    coordinator_dashboard,
    route="/dashboard/coordinator",
    on_load=[AuthState.check_auth, MainState.load_dashboard_data],
    title="Coordinator Dashboard",
)
app.add_page(
    maestra_dashboard,
    route="/dashboard/maestra",
    on_load=[AuthState.check_auth, MaestraState.load_assigned_students],
    title="Panel de Docente| Ender Ávila",
)
app.add_page(boletin_page, route="/boletin", title="Boletín Informativo | Ender Ávila")
app.add_page(batch_boletin_page, route="/boletines-lote")
#app.add_page(seccion_page, route="/boletines-seccion", title="Boletines por Sección | Ender Ávila")
app.add_page(
    student_performance, 
    route="/student-performance/[student_id]",
    on_load=StudentPerformanceState.load_student_data,
    title="Rendimiento del Estudiante | Ender Ávila"
)
app.add_page(index, route="/", on_load=AuthState.check_auth)