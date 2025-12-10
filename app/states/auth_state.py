import reflex as rx
import asyncio
import logging
import random
from app.utils.mongo import get_collection
import re

# Define pastel color schemes available in Radix
PASTEL_COLOR_SCHEMES = ["grass", "sky", "plum", "amber", "crimson", "teal", "cyan", "mint", "lime", "gold"]

class AuthState(rx.State):
    """Handle user authentication state and actions."""

    user: dict[str, str | int | list | dict | bool | None] | None = None
    is_loading: bool = False
    error_message: str = ""
    reg_first_name: str = ""
    reg_last_name: str = ""
    reg_email: str = ""
    reg_password: str = ""
    reg_confirm_password: str = ""
    reg_cedula: str = ""
    reg_birth_date: str = ""
    reg_gender: str = ""
    reg_ethnicity: str = ""
    reg_address: str = ""
    reg_role: str = "docente"
    reg_level_media: bool = False
    reg_level_primaria: bool = False
    reg_primaria_role: str = ""
    reg_primaria_grado_aula: str = ""
    reg_assignments_media: list[dict[str, str]] = [
        {"area": "", "grado": "", "seccion": ""}
    ]
    reg_assignments_primaria: list[dict[str, str]] = [{"area": "", "grado": ""}]
    selected_pastel_color: str = "grass" # Default color scheme

    # Password validation state
    password_length_ok: bool = False
    password_has_uppercase: bool = False
    password_has_lowercase: bool = False
    password_has_number: bool = False
    passwords_match: bool = False

    @rx.var
    def user_role(self) -> str:
        """Get the role of the current user."""
        if self.user:
            return (
                self.user.get("rol", "teacher")
                if "rol" in self.user
                else self.user.get("role", "teacher")
            )
        return ""

    @rx.var
    def is_password_valid(self) -> bool:
        """Check if all password criteria are met."""
        return (
            self.password_length_ok
            and self.password_has_uppercase
            and self.password_has_lowercase
            and self.password_has_number
        )

    @rx.event
    def validate_password(self, password: str):
        """Validate password criteria in real-time."""
        self.reg_password = password
        self.password_length_ok = len(password) >= 8
        self.password_has_uppercase = bool(re.search(r"[A-Z]", password))
        self.password_has_lowercase = bool(re.search(r"[a-z]", password))
        self.password_has_number = bool(re.search(r"\d", password))
        self.passwords_match = password == self.reg_confirm_password and password != ""

    @rx.event
    def set_reg_role(self, role: str):
        self.reg_role = role

    @rx.event
    def toggle_level_media(self, val: bool):
        self.reg_level_media = val

    @rx.event
    def toggle_level_primaria(self, val: bool):
        self.reg_level_primaria = val

    @rx.event
    def set_reg_primaria_role(self, role: str):
        self.reg_primaria_role = role

    @rx.event
    def set_reg_cedula(self, cedula: str):
        self.reg_cedula = cedula

    @rx.event
    def set_reg_birth_date(self, birth_date: str):
        self.reg_birth_date = birth_date

    @rx.event
    def set_reg_gender(self, gender: str):
        self.reg_gender = gender

    @rx.event
    def set_reg_ethnicity(self, ethnicity: str):
        self.reg_ethnicity = ethnicity

    @rx.event
    def set_reg_address(self, address: str):
        self.reg_address = address

    @rx.event
    def set_reg_primaria_grado_aula(self, grado: str):
        self.reg_primaria_grado_aula = grado

    @rx.event
    def add_media_assignment(self):
        self.reg_assignments_media.append({"area": "", "grado": "", "seccion": ""})

    @rx.event
    def remove_media_assignment(self, index: int):
        if len(self.reg_assignments_media) > 1:
            self.reg_assignments_media.pop(index)

    @rx.event
    def update_media_assignment(self, index: int, field: str, value: str):
        self.reg_assignments_media[index][field] = value

    @rx.event
    def add_primaria_assignment(self):
        self.reg_assignments_primaria.append({"area": "", "grado": ""})

    @rx.event
    def remove_primaria_assignment(self, index: int):
        if len(self.reg_assignments_primaria) > 1:
            self.reg_assignments_primaria.pop(index)

    @rx.event
    def update_primaria_assignment(self, index: int, field: str, value: str):
        self.reg_assignments_primaria[index][field] = value

    @rx.event
    async def login(self, form_data: dict):
        """Handle login form submission."""
        self.is_loading = True
        self.error_message = ""
        yield
        email = form_data.get("email", "")
        password = form_data.get("password", "")
        try:
            docentes_col = get_collection("docentes")
            user_doc = docentes_col.find_one({"email": email, "password": password})
            if user_doc:
                user_doc["_id"] = str(user_doc["_id"])
                self.user = user_doc
                role = user_doc.get("rol")
                niveles = user_doc.get("niveles", [])

                if role == "docente":
                    if niveles == ["Primaria"]:
                        target_role = "maestra"
                    else:
                        target_role = "teacher"
                elif role in ["coordinador", "directivo"]:
                    target_role = "coordinator"
                elif role == "administrativo":
                    target_role = "maestra"
                else:
                    target_role = "teacher"  # Fallback por si el rol no está definido
                self.user["role"] = target_role
                
                # Set a random pastel color upon successful login
                self.selected_pastel_color = random.choice(PASTEL_COLOR_SCHEMES)
                self.is_loading = False
                yield rx.redirect(f"/dashboard/{target_role}")
            else:
                self.error_message = "Credenciales inválidas."
                self.is_loading = False
        except Exception as e:
            logging.exception(f"Login error: {e}")
            self.error_message = f"Error de conexión: {str(e)}"
            self.is_loading = False

    @rx.event
    async def register(self):
        """Handle registration form submission with complex data."""
        self.is_loading = True
        self.error_message = ""

        required_fields = [
            self.reg_first_name, self.reg_last_name, self.reg_email,
            self.reg_cedula, self.reg_birth_date, self.reg_gender,
            self.reg_ethnicity, self.reg_address, self.reg_password,
            self.reg_confirm_password, self.reg_role
        ]
        if any(not field or not str(field).strip() for field in required_fields):
            self.error_message = "Por favor complete los campos obligatorios."
            self.is_loading = False
            return

        # Validar que si se selecciona Primaria, se elija un rol.
        if self.reg_level_primaria and not self.reg_primaria_role:
            self.error_message = "Por favor, seleccione el tipo de docente para Inicial y Primaria."
            self.is_loading = False
            return

        if not self.is_password_valid or not self.passwords_match:
            self.error_message = "Por favor, asegúrese de que la contraseña cumpla con todos los criterios."
            self.is_loading = False
        try:
            docentes_col = get_collection("docentes")
            if docentes_col.find_one({"email": self.reg_email}):
                self.error_message = "Este correo electrónico ya está registrado."
                self.is_loading = False
                return
            levels = []
            if self.reg_level_media:
                levels.append("Media")
            if self.reg_level_primaria:
                levels.append("Primaria")
            assignments = []
            if self.reg_level_media:
                for a in self.reg_assignments_media:
                    if a["area"] and a["grado"]:
                        assignments.append({"nivel": "Media", **a})

            if self.reg_level_primaria:
                if self.reg_primaria_role == "aula" and self.reg_primaria_grado_aula:
                    assignments.append({"nivel": "Primaria", "area": "Aula", "grado": self.reg_primaria_grado_aula, "seccion": "U"})
                elif self.reg_primaria_role == "mph":
                    for a in self.reg_assignments_primaria:
                        if a["area"] and a["grado"]:
                            assignments.append({"nivel": "Primaria", **a})

            new_user = {
                "nombres": self.reg_first_name,
                "apellidos": self.reg_last_name,
                "email": self.reg_email,
                "password": self.reg_password,
                "cedula": self.reg_cedula,
                "fecha_nacimiento": self.reg_birth_date,
                "genero": self.reg_gender,
                "etnia": self.reg_ethnicity,
                "direccion": self.reg_address,
                "rol": self.reg_role,
                "niveles": levels,
                "asignaciones": assignments,
            }
            docentes_col.insert_one(new_user)
            self.is_loading = False
            yield rx.redirect("/login")
        except Exception as e:
            logging.exception(f"Registration error: {e}")
            self.error_message = f"Error al registrar: {str(e)}"
            self.is_loading = False

    @rx.event
    def logout(self):
        """Clear user session and redirect to login."""
        yield rx.remove_cookie("token")
        self.user = None
        self.reg_first_name = ""
        self.reg_last_name = ""
        self.reg_email = ""
        self.reg_password = ""
        self.reg_confirm_password = ""
        self.password_length_ok = False
        self.password_has_uppercase = False
        self.password_has_lowercase = False
        self.password_has_number = False
        self.passwords_match = False
        self.reg_assignments_media = [{"area": "", "grado": "", "seccion": ""}]
        self.reg_assignments_primaria = [{"area": "", "grado": ""}]
        self.selected_pastel_color = "grass" # Reset color on logout
        return rx.redirect("/login")

    @rx.event
    def check_auth(self):
        """Verify user is logged in and redirect to correct dashboard based on role."""
        if self.user is None:
            return rx.redirect("/login")
        role = self.user.get("role", "teacher")
        current_path = self.router.page.path
        expected_path = f"/dashboard/{role}"
        if current_path == "/" or (
            "/dashboard/" in current_path and expected_path not in current_path
        ):
            return rx.redirect(expected_path)