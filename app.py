from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
)
from functools import wraps
from db import get_connection

app = Flask(__name__)
app.secret_key = "clave-super-secreta"


# =========================================
#   DECORADORES DE SEGURIDAD
# =========================================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated_function


def role_required(*roles):
    """Restringe una vista a uno o varios roles: ADMIN, CATEQUISTA, LECTOR"""

    def wrapper(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            user_role = session.get("rol")
            if user_role not in roles:
                flash("No tienes permisos para acceder a esta sección.", "danger")
                return redirect(url_for("index"))
            return f(*args, **kwargs)

        return decorated_function

    return wrapper


# =========================================
#   AUTENTICACIÓN
# =========================================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id_usuario, username, rol
            FROM usuario_web
            WHERE username = ? AND password = ?
            """,
            (username, password),
        )
        user = cursor.fetchone()
        conn.close()

        if user:
            session["user_id"] = user.id_usuario
            session["username"] = user.username
            session["rol"] = user.rol
            flash(f"Bienvenido {user.username}", "success")
            return redirect(url_for("index"))
        else:
            flash("Credenciales incorrectas", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("login"))


# =========================================
#   DASHBOARD
# =========================================
@app.route("/")
@login_required
def index():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM catequizando")
    total_catequizandos = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM catequizando WHERE estado = 'ACTIVO'")
    catequizandos_activos = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM catequizando WHERE estado <> 'ACTIVO'")
    catequizandos_inactivos = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM parroquia")
    total_parroquias = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM grupo")
    total_grupos = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM inscripcion")
    total_inscripciones = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "index.html",
        total_catequizandos=total_catequizandos,
        catequizandos_activos=catequizandos_activos,
        catequizandos_inactivos=catequizandos_inactivos,
        total_parroquias=total_parroquias,
        total_grupos=total_grupos,
        total_inscripciones=total_inscripciones,
    )


# =========================================
#   CATEQUIZANDOS CRUD
# =========================================
@app.route("/catequizandos")
@login_required
def catequizando_list():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id_catequizando, nombres, apellidos, fecha_nac, estado
        FROM catequizando
        ORDER BY id_catequizando DESC
        """
    )
    catequizandos = cursor.fetchall()
    conn.close()
    return render_template("catequizando_list.html", catequizandos=catequizandos)


@app.route("/catequizandos/nuevo", methods=["GET", "POST"])
@login_required
@role_required("ADMIN", "CATEQUISTA")
def catequizando_nuevo():
    if request.method == "POST":
        nombres = request.form.get("nombres")
        apellidos = request.form.get("apellidos")
        fecha_nac = request.form.get("fecha_nac")
        sexo = request.form.get("sexo") or None
        id_parroquia_origen = request.form.get("id_parroquia_origen") or None
        doc_identidad = request.form.get("doc_identidad") or None
        email_tutor = request.form.get("email_tutor") or None
        telefono_tutor = request.form.get("telefono_tutor") or None
        direccion = request.form.get("direccion") or None
        estado = request.form.get("estado") or "ACTIVO"

        if not nombres or not apellidos or not fecha_nac:
            flash("Nombres, apellidos y fecha de nacimiento son obligatorios.", "danger")
            return redirect(url_for("catequizando_nuevo"))

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO catequizando
                (nombres, apellidos, fecha_nac, sexo,
                 id_parroquia_origen, doc_identidad,
                 email_tutor, telefono_tutor, direccion, estado)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    nombres,
                    apellidos,
                    fecha_nac,
                    sexo,
                    id_parroquia_origen,
                    doc_identidad,
                    email_tutor,
                    telefono_tutor,
                    direccion,
                    estado,
                ),
            )
            conn.commit()
            flash("Catequizando registrado correctamente.", "success")
        except Exception as ex:
            conn.rollback()
            flash(f"Error al registrar catequizando: {ex}", "danger")
        finally:
            conn.close()

        return redirect(url_for("catequizando_list"))

    # GET
    return render_template("catequizando_form.html")


@app.route("/catequizandos/<int:id>/editar", methods=["GET", "POST"])
@login_required
@role_required("ADMIN", "CATEQUISTA")
def catequizando_editar(id):
    conn = get_connection()
    cursor = conn.cursor()

    if request.method == "POST":
        nombres = request.form.get("nombres")
        apellidos = request.form.get("apellidos")
        fecha_nac = request.form.get("fecha_nac")
        sexo = request.form.get("sexo") or None
        id_parroquia_origen = request.form.get("id_parroquia_origen") or None
        doc_identidad = request.form.get("doc_identidad") or None
        email_tutor = request.form.get("email_tutor") or None
        telefono_tutor = request.form.get("telefono_tutor") or None
        direccion = request.form.get("direccion") or None
        estado = request.form.get("estado") or "ACTIVO"

        if not nombres or not apellidos or not fecha_nac:
            flash("Nombres, apellidos y fecha de nacimiento son obligatorios.", "danger")
            return redirect(url_for("catequizando_editar", id=id))

        try:
            cursor.execute(
                """
                UPDATE catequizando
                SET nombres = ?, apellidos = ?, fecha_nac = ?, sexo = ?,
                    id_parroquia_origen = ?, doc_identidad = ?,
                    email_tutor = ?, telefono_tutor = ?, direccion = ?, estado = ?
                WHERE id_catequizando = ?
                """,
                (
                    nombres,
                    apellidos,
                    fecha_nac,
                    sexo,
                    id_parroquia_origen,
                    doc_identidad,
                    email_tutor,
                    telefono_tutor,
                    direccion,
                    estado,
                    id,
                ),
            )
            conn.commit()
            flash("Catequizando actualizado correctamente.", "success")
        except Exception as ex:
            conn.rollback()
            flash(f"Error al actualizar catequizando: {ex}", "danger")
        finally:
            conn.close()

        return redirect(url_for("catequizando_list"))

    # GET: obtener datos
    cursor.execute(
        """
        SELECT id_catequizando, nombres, apellidos, fecha_nac, sexo,
               id_parroquia_origen, doc_identidad, email_tutor,
               telefono_tutor, direccion, estado
        FROM catequizando
        WHERE id_catequizando = ?
        """,
        (id,),
    )
    catequizando = cursor.fetchone()
    conn.close()

    if not catequizando:
        flash("Catequizando no encontrado.", "warning")
        return redirect(url_for("catequizando_list"))

    return render_template("catequizando_edit.html", catequizando=catequizando)


@app.route("/catequizandos/<int:id>/eliminar")
@login_required
@role_required("ADMIN", "CATEQUISTA")
def catequizando_eliminar(id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM catequizando WHERE id_catequizando = ?", (id,))
        conn.commit()
        flash("Catequizando eliminado.", "info")
    except Exception as ex:
        conn.rollback()
        flash(
            "No se pudo eliminar el catequizando (puede tener inscripciones asociadas).",
            "danger",
        )
    finally:
        conn.close()

    return redirect(url_for("catequizando_list"))


# =========================================
#   PARROQUIAS CRUD (solo ADMIN)
# =========================================
@app.route("/parroquias")
@login_required
@role_required("ADMIN")
def parroquia_list():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id_parroquia, nombre, zona, direccion,
               contacto_email, contacto_telefono, activo
        FROM parroquia
        ORDER BY nombre
        """
    )
    parroquias = cursor.fetchall()
    conn.close()
    return render_template("parroquia_list.html", parroquias=parroquias)


@app.route("/parroquias/nueva", methods=["GET", "POST"])
@login_required
@role_required("ADMIN")
def parroquia_nueva():
    if request.method == "POST":
        nombre = request.form.get("nombre")
        zona = request.form.get("zona")
        direccion = request.form.get("direccion")
        contacto_email = request.form.get("contacto_email")
        contacto_telefono = request.form.get("contacto_telefono")
        activo = 1 if request.form.get("activo") == "on" else 0

        if not nombre:
            flash("El nombre de la parroquia es obligatorio.", "danger")
            return redirect(url_for("parroquia_nueva"))

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO parroquia
                (nombre, zona, direccion, contacto_email, contacto_telefono, activo)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    nombre,
                    zona,
                    direccion,
                    contacto_email,
                    contacto_telefono,
                    activo,
                ),
            )
            conn.commit()
            flash("Parroquia creada correctamente.", "success")
        except Exception as ex:
            conn.rollback()
            flash(f"Error al crear parroquia: {ex}", "danger")
        finally:
            conn.close()

        return redirect(url_for("parroquia_list"))

    return render_template("parroquia_form.html")


@app.route("/parroquias/<int:id>/editar", methods=["GET", "POST"])
@login_required
@role_required("ADMIN")
def parroquia_editar(id):
    conn = get_connection()
    cursor = conn.cursor()

    if request.method == "POST":
        nombre = request.form.get("nombre")
        zona = request.form.get("zona")
        direccion = request.form.get("direccion")
        contacto_email = request.form.get("contacto_email")
        contacto_telefono = request.form.get("contacto_telefono")
        activo = 1 if request.form.get("activo") == "on" else 0

        if not nombre:
            flash("El nombre de la parroquia es obligatorio.", "danger")
            return redirect(url_for("parroquia_editar", id=id))

        try:
            cursor.execute(
                """
                UPDATE parroquia
                SET nombre = ?, zona = ?, direccion = ?,
                    contacto_email = ?, contacto_telefono = ?, activo = ?
                WHERE id_parroquia = ?
                """,
                (
                    nombre,
                    zona,
                    direccion,
                    contacto_email,
                    contacto_telefono,
                    activo,
                    id,
                ),
            )
            conn.commit()
            flash("Parroquia actualizada correctamente.", "success")
        except Exception as ex:
            conn.rollback()
            flash(f"Error al actualizar parroquia: {ex}", "danger")
        finally:
            conn.close()

        return redirect(url_for("parroquia_list"))

    # GET
    cursor.execute(
        """
        SELECT id_parroquia, nombre, zona, direccion,
               contacto_email, contacto_telefono, activo
        FROM parroquia
        WHERE id_parroquia = ?
        """,
        (id,),
    )
    parroquia = cursor.fetchone()
    conn.close()

    if not parroquia:
        flash("Parroquia no encontrada.", "warning")
        return redirect(url_for("parroquia_list"))

    return render_template("parroquia_edit.html", parroquia=parroquia)


@app.route("/parroquias/<int:id>/eliminar")
@login_required
@role_required("ADMIN")
def parroquia_eliminar(id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM parroquia WHERE id_parroquia = ?", (id,))
        conn.commit()
        flash("Parroquia eliminada.", "info")
    except Exception as ex:
        conn.rollback()
        flash(
            "No se pudo eliminar la parroquia (puede tener grupos o datos relacionados).",
            "danger",
        )
    finally:
        conn.close()

    return redirect(url_for("parroquia_list"))


# =========================================
#   USUARIOS DEL SISTEMA (solo ADMIN)
# =========================================
@app.route("/usuarios")
@login_required
@role_required("ADMIN")
def usuario_list():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id_usuario, username, rol
        FROM usuario_web
        ORDER BY username
        """
    )
    usuarios = cursor.fetchall()
    conn.close()
    return render_template("usuario_list.html", usuarios=usuarios)


@app.route("/usuarios/nuevo", methods=["GET", "POST"])
@login_required
@role_required("ADMIN")
def usuario_nuevo():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        rol = request.form.get("rol")

        if not username or not password or not rol:
            flash("Usuario, contraseña y rol son obligatorios.", "danger")
            return redirect(url_for("usuario_nuevo"))

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO usuario_web (username, password, rol)
                VALUES (?, ?, ?)
                """,
                (username, password, rol),
            )
            conn.commit()
            flash("Usuario creado correctamente.", "success")
        except Exception as ex:
            conn.rollback()
            flash(f"Error al crear usuario: {ex}", "danger")
        finally:
            conn.close()

        return redirect(url_for("usuario_list"))

    return render_template("usuario_form.html")


# =========================================
#   MAIN
# =========================================
if __name__ == "__main__":
    app.run(debug=True)
