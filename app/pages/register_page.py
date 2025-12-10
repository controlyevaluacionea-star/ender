import reflex as rx
from app.states.auth_state import AuthState


def assignment_row_media(item: dict, index: int) -> rx.Component:
    return rx.el.div(
        rx.el.select(
            rx.el.option("Área de Formación", value="", disabled=True),
            rx.el.option("Matemáticas", value="Matemáticas"),
            rx.el.option("Física", value="Física"),
            rx.el.option("Química", value="Química"),
            rx.el.option("Biología, Ambiente y Tecnología", value="Biología, Ambiente y Tecnología"),
            rx.el.option("Idiomas", value="idiomas"),
            rx.el.option("Lengua y Literatura", value="Lengua y Literatura"),
            rx.el.option("Educación Física", value="Educación Física"),
            rx.el.option("Geografía, Historia y Ciudadanía", value="Geografía, Historia y Ciudadanía"),
            rx.el.option("Arte y Patrimonio", value="Arte y Patrimonio"),
            rx.el.option("Formación para la Soberanía Nacional", value="Formación para la Soberanía Nacional"),
            rx.el.option("Educación en Valores", value="Educación en Valores"),
            rx.el.option("Grupos de Creación, recreación y producción", value="Grupos de Creación, recreación y producción"),
            rx.el.option("Wayuunaiki", value="Wayuunaiki"),
            rx.el.option("Ciencias de la Tierra", value="Ciencias de la Tierra"),
            rx.el.option("Orientación Vocacional", value="Orientación Vocacional"),
            
            value=item["area"],
            on_change=lambda v: AuthState.update_media_assignment(index, "area", v),
            class_name="w-full p-2 border rounded bg-white",
        ),
        rx.el.select(
            rx.el.option("Grado", value="", disabled=True),
            rx.el.option("1er Año", value="9"), # Corresponde a 7mo
            rx.el.option("2do Año", value="10"), # Corresponde a 8vo
            rx.el.option("3er Año", value="11"), # Corresponde a 9no
            rx.el.option("4to Año", value="12"), # Corresponde a 10mo
            rx.el.option("5to Año", value="13"), # Corresponde a 11vo
            value=item["grado"],
            on_change=lambda v: AuthState.update_media_assignment(index, "grado", v),
            class_name="w-full p-2 border rounded bg-white",
        ),
        rx.el.select(
            rx.el.option("Sección", value="", disabled=True),
            rx.el.option("A", value="A"),
            rx.el.option("B", value="B"),
            value=item["seccion"],
            on_change=lambda v: AuthState.update_media_assignment(index, "seccion", v),
            class_name="w-full p-2 border rounded bg-white",
        ),
        rx.el.button(
            rx.icon("trash", size=16),
            on_click=lambda: AuthState.remove_media_assignment(index),
            type="button",
            class_name="p-2 text-red-500 hover:bg-red-50 rounded",
        ),
        class_name="grid grid-cols-[1.5fr_1fr_1fr_auto] gap-2 mb-2",
    )


def assignment_row_primaria(item: dict, index: int) -> rx.Component:
    return rx.el.div(
        rx.el.select(
            rx.el.option("Área de Formación", value="", disabled=True),
            rx.el.option("Educación Física", value="Educación Física"),
            rx.el.option("Educación en Valores", value="Educación en Valores"),
            rx.el.option("Inglés", value="Inglés"),
            rx.el.option("Wayuunaiki", value="Wayuunaiki"),
            value=item["area"],
            on_change=lambda v: AuthState.update_primaria_assignment(index, "area", v),
            class_name="w-full p-2 border rounded bg-white", # Seccion is handled in the state for MPH
        ),
        rx.el.select(
            rx.el.option("Grado", value="", disabled=True),
            rx.el.option("Grupo 1", value="1"),
            rx.el.option("Grupo 2", value="2"),
            rx.el.option("1er Grado", value="3"),
            rx.el.option("2do Grado", value="4"),
            rx.el.option("3er Grado", value="5"),
            rx.el.option("4to Grado", value="6"),
            rx.el.option("5to Grado", value="7"),
            rx.el.option("6to Grado", value="8"),
            value=item["grado"],
            on_change=lambda v: AuthState.update_primaria_assignment(index, "grado", v),
            class_name="w-full p-2 border rounded bg-white",
        ),
        rx.el.button(
            rx.icon("trash", size=16),
            on_click=lambda: AuthState.remove_primaria_assignment(index),
            type="button",
            class_name="p-2 text-red-500 hover:bg-red-50 rounded",
        ),
        class_name="grid grid-cols-[2fr_1fr_auto] gap-2 mb-2",
    )

def password_strength_indicator(is_met: bool, text: str) -> rx.Component:
    """A component to display a password validation criterion."""
    return rx.el.div(
        rx.icon(
            "check_circle_2",
            size=16,
            class_name=rx.cond(
                is_met, "text-green-500", "text-gray-300"
            ),
        ),
        rx.el.span(
            text, class_name=rx.cond(is_met, "text-gray-700", "text-gray-400")
        ),
        class_name="flex items-center space-x-2 text-sm",
    )

def register_page() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.div(
                rx.el.div(
                    rx.el.h2(
                        "Registro Docente",
                        class_name="text-3xl font-bold text-gray-900 mb-2",
                    ),
                    rx.el.p(
                        "Complete el formulario para crear su cuenta.",
                        class_name="text-gray-500 mb-8",
                    ),
                    rx.cond(
                        AuthState.error_message != "",
                        rx.el.div(
                            rx.icon(
                                "badge_alert", class_name="h-5 w-5 text-red-500 mr-2"
                            ),
                            rx.el.span(
                                AuthState.error_message,
                                class_name="text-sm text-red-600 font-medium",
                            ),
                            class_name="bg-red-50 border border-red-100 rounded-lg p-4 flex items-center mb-6 animate-fade-in",
                        ),
                    ),
                    rx.el.div(
                        rx.el.div(
                            rx.el.label(
                                "Nombres",
                                class_name="block text-sm font-semibold text-gray-700 mb-1",
                            ),
                            rx.el.input(
                                placeholder="Nombres",
                                on_change=AuthState.set_reg_first_name,
                                required=True,
                                class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none",
                            ),
                        ),
                        rx.el.div(
                            rx.el.label(
                                "Apellidos",
                                class_name="block text-sm font-semibold text-gray-700 mb-1",
                            ),
                            rx.el.input(
                                placeholder="Apellidos",
                                on_change=AuthState.set_reg_last_name,
                                required=True,
                                class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none",
                            ),
                        ),
                        class_name="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4",
                    ),
                    rx.el.div(
                        rx.el.label(
                            "Correo Electrónico",
                            class_name="block text-sm font-semibold text-gray-700 mb-1",
                        ),
                        rx.el.input(
                            type="email",
                            placeholder="correo@ejemplo.com",
                            on_change=AuthState.set_reg_email,
                            required=True,
                            class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none mb-4",
                        ),
                    ),
                    rx.el.div(
                        rx.el.div(
                            rx.el.label(
                                "Cédula de Identidad",
                                class_name="block text-sm font-semibold text-gray-700 mb-1",
                            ),
                            rx.el.input(
                                placeholder="V-12345678",
                                on_change=AuthState.set_reg_cedula,
                                required=True,
                                class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none",
                            ),
                        ),
                        rx.el.div(
                            rx.el.label(
                                "Fecha de Nacimiento",
                                class_name="block text-sm font-semibold text-gray-700 mb-1",
                            ),
                            rx.el.input(
                                type="date",
                                on_change=AuthState.set_reg_birth_date,
                                required=True,
                                class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none",
                            ),
                        ),
                        class_name="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4",
                    ),
                    rx.el.div(
                        rx.el.div(
                            rx.el.label(
                                "Género",
                                class_name="block text-sm font-semibold text-gray-700 mb-1",
                            ),
                            rx.el.select(
                                rx.el.option("Seleccione", value="", default=True),
                                rx.el.option("Masculino", value="masculino"),
                                rx.el.option("Femenino", value="femenino"),
                                on_change=AuthState.set_reg_gender,
                                value=AuthState.reg_gender,
                                required=True,
                                class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none",
                            ),
                        ),
                        rx.el.div(
                            rx.el.label(
                                "Etnia",
                                class_name="block text-sm font-semibold text-gray-700 mb-1",
                            ),
                            rx.el.select(
                                rx.el.option("Seleccione", value="", default=True),
                                rx.el.option("Wayuu", value="wayuu"),
                                rx.el.option("Añú", value="anu"),
                                rx.el.option("No indígena", value="no_indigena"),
                                rx.el.option("Otro", value="otro"),
                                on_change=AuthState.set_reg_ethnicity,
                                value=AuthState.reg_ethnicity,
                                required=True,
                                class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none",
                            ),
                        ),
                        class_name="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4",
                    ),
                    rx.el.div(
                        rx.el.label("Dirección", class_name="block text-sm font-semibold text-gray-700 mb-1"),
                        rx.el.input(
                            placeholder="Dirección de habitación",
                            on_change=AuthState.set_reg_address,
                            required=True,
                            class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none mb-4",
                        ),
                    ),
                    rx.el.div(
                        # Fila para los campos de contraseña
                        rx.el.div(
                            rx.el.div(
                                rx.el.label(
                                    "Contraseña",
                                    class_name="block text-sm font-semibold text-gray-700 mb-1",
                                ),
                                rx.el.input(
                                    type="password",
                                    placeholder="••••••••",
                                    on_change=AuthState.validate_password,
                                    required=True,
                                    class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none",
                                ),
                            ),
                            rx.el.div(
                                rx.el.label(
                                    "Confirmar Contraseña",
                                    class_name="block text-sm font-semibold text-gray-700 mb-1",
                                ),
                                rx.el.input(
                                    type="password",
                                    placeholder="••••••••",
                                    on_change=AuthState.set_reg_confirm_password,
                                    required=True,
                                    class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none",
                                ),
                            ),
                            class_name="grid grid-cols-1 md:grid-cols-2 gap-4",
                        ),
                        # Fila para los indicadores de validación
                        rx.el.div(
                            rx.el.div(
                                password_strength_indicator(AuthState.password_length_ok, "8+ caracteres"),
                                password_strength_indicator(AuthState.password_has_uppercase, "Una mayúscula"),
                                password_strength_indicator(AuthState.password_has_lowercase, "Una minúscula"),
                                password_strength_indicator(AuthState.password_has_number, "Un número"),
                                rx.cond(AuthState.reg_confirm_password,
                                    password_strength_indicator(AuthState.passwords_match, "Las contraseñas coinciden")
                                ),
                                class_name="grid grid-cols-2 md:grid-cols-3 gap-x-4 gap-y-2",
                            ),
                            class_name="mt-3 p-3 bg-gray-50 rounded-lg border border-gray-200",
                        ),
                        class_name="mb-6",
                    ),
                    rx.el.div(
                        rx.el.label(
                            "Rol",
                            class_name="block text-sm font-semibold text-gray-700 mb-2",
                        ),
                        rx.el.select(
                            rx.el.option("Docente", value="docente"),
                            rx.el.option("Coordinador", value="coordinador"),
                            rx.el.option("Directivo", value="directivo"),
                            rx.el.option("Administrativo", value="administrativo"),
                            value=AuthState.reg_role,
                            required=True,
                            on_change=AuthState.set_reg_role,
                            class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none mb-6",
                        ),
                    ),
                    rx.el.div(
                        rx.el.label(
                            "Niveles de Enseñanza",
                            class_name="block text-sm font-semibold text-gray-700 mb-2",
                        ),
                        rx.el.div(
                            rx.el.label(
                                rx.el.input(
                                    type="checkbox",
                                    on_change=AuthState.toggle_level_media,
                                    class_name="mr-2 rounded text-violet-600 focus:ring-violet-500",
                                ),
                                "Educ. Media General",
                                class_name="flex items-center mr-4",
                            ),
                            rx.el.label(
                                rx.el.input( 
                                    type="checkbox",
                                    on_change=AuthState.toggle_level_primaria,
                                    class_name="mr-2 rounded text-violet-600 focus:ring-violet-500",
                                ),
                                "Educ. Inicial y Primaria",
                                class_name="flex items-center",
                            ),
                            class_name="flex flex-wrap gap-4 mb-6 p-4 bg-gray-50 rounded-lg border border-gray-200",
                        ),
                    ),
                    rx.cond(
                        AuthState.reg_level_media,
                        rx.el.div(
                            rx.el.h3(
                                "Asignaturas de Media",
                                class_name="text-sm font-bold text-gray-700 mb-2 uppercase",
                            ),
                            rx.el.div(
                                rx.foreach(
                                    AuthState.reg_assignments_media,
                                    lambda item, idx: assignment_row_media(item, idx),
                                ),
                                class_name="space-y-2",
                            ),
                            rx.el.button(
                                "+ Agregar Área de Formación",
                                on_click=AuthState.add_media_assignment,
                                class_name="mt-2 text-sm text-violet-600 font-medium hover:text-violet-700",
                            ),
                            class_name="mb-6 p-4 border border-violet-100 bg-violet-50 rounded-lg",
                        ),
                    ),
                    rx.cond(
                        AuthState.reg_level_primaria,
                        rx.el.div(
                            rx.el.div(
                                rx.el.label(
                                    "Tipo de Docente (Inicial y Primaria)",
                                    class_name="block text-sm font-semibold text-gray-700 mb-2",
                                ),
                                rx.el.select(
                                    rx.el.option("Seleccione un tipo", value="", disabled=True),
                                    rx.el.option("Docente de Aula", value="aula"),
                                    rx.el.option("MPH", value="mph"),
                                    on_change=AuthState.set_reg_primaria_role,
                                    value=AuthState.reg_primaria_role,
                                    required=True,
                                    class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none",
                                ),
                                class_name="mb-4",
                            ),
                            class_name="p-4 border-b border-gray-200",
                        ),
                    ),
                    rx.cond(
                        AuthState.reg_primaria_role == "aula",
                        rx.el.div(
                            rx.el.label(
                                "Grado Asignado (Aula)",
                                class_name="block text-sm font-semibold text-gray-700 mb-2",
                            ),
                            rx.el.select(
                                rx.el.option("Seleccione un grado", value="", disabled=True),
                                rx.el.option("Grupo 1", value="1"),
                                rx.el.option("Grupo 2", value="2"),
                                rx.el.option("1er Grado", value="3"),
                                rx.el.option("2do Grado", value="4"),
                                rx.el.option("3er Grado", value="5"),
                                rx.el.option("4to Grado", value="6"),
                                rx.el.option("5to Grado", value="7"),
                                rx.el.option("6to Grado", value="8"),
                                on_change=AuthState.set_reg_primaria_grado_aula,
                                value=AuthState.reg_primaria_grado_aula,
                                class_name="w-full px-4 py-2 rounded-lg border border-gray-300 focus:ring-2 focus:ring-violet-200 outline-none",
                            ),
                            class_name="mb-6 p-4 border border-green-100 bg-green-50 rounded-lg",
                        ),
                    ),
                    rx.cond(
                        AuthState.reg_primaria_role == "mph",
                        rx.el.div(
                            rx.el.h3(
                                "Asignaturas de Primaria (Especialista)",
                                class_name="text-sm font-bold text-gray-700 mb-2 uppercase",
                            ),
                            rx.el.div(
                                rx.foreach(
                                    AuthState.reg_assignments_primaria,
                                    lambda item, idx: assignment_row_primaria(
                                        item, idx
                                    ),
                                ),
                                class_name="space-y-2",
                            ),
                            rx.el.button(
                                "+ Agregar Asignatura",
                                on_click=AuthState.add_primaria_assignment,
                                class_name="mt-2 text-sm text-violet-600 font-medium hover:text-violet-700",
                            ),
                            class_name="mb-6 p-4 border border-orange-100 bg-orange-50 rounded-lg",
                        ),
                    ),
                    rx.el.button(
                        rx.cond(
                            AuthState.is_loading,
                            rx.el.div(
                                rx.spinner(size="2", class_name="text-white mr-2"),
                                "Registrando...",
                                class_name="flex items-center justify-center",
                            ),
                            "Registrar Usuario",
                        ),
                        on_click=AuthState.register,
                        disabled=AuthState.is_loading,
                        class_name="w-full py-3.5 rounded-xl bg-violet-600 text-white font-semibold hover:bg-violet-700 active:bg-violet-800 transition-all shadow-lg shadow-violet-200 disabled:opacity-70 disabled:cursor-not-allowed",
                    ),
                    rx.el.div(
                        rx.el.span(
                            "¿Ya tiene una cuenta? ", class_name="text-gray-500"
                        ),
                        rx.el.a(
                            "Iniciar Sesión",
                            href="/login",
                            class_name="text-violet-600 font-semibold hover:text-violet-700 hover:underline transition-colors",
                        ),
                        class_name="mt-8 text-center text-sm",
                    ),
                ),
                class_name="w-full max-w-lg bg-white p-8 md:p-10 rounded-3xl shadow-xl border border-gray-100 max-h-[90vh] overflow-y-auto",
            ),
            class_name="flex min-h-screen w-full items-center justify-center bg-gray-50 p-4",
        ),
        class_name="font-['Inter']",
    )