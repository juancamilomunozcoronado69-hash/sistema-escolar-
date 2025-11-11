
import os
from datetime import date, datetime
from functools import wraps

from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "school.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev_secret_change_me")
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"


# -------------------- MODELS --------------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'rector' or 'docente'
    is_active = db.Column(db.Boolean, default=True)

    docente = db.relationship("Docente", backref="user", uselist=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Docente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    nombre = db.Column(db.String(120), nullable=False)
    documento = db.Column(db.String(50), unique=True, nullable=False)
    contacto = db.Column(db.String(120), nullable=True)


class Estudiante(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    documento = db.Column(db.String(50), unique=True, nullable=False)
    fecha_nac = db.Column(db.String(20))
    contacto = db.Column(db.String(120))
    estado = db.Column(db.String(20), default="activo")


class Grado(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.Integer, nullable=False)  # 0 a 11
    anio_lectivo = db.Column(db.Integer, nullable=False)


class Curso(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    grado_id = db.Column(db.Integer, db.ForeignKey("grado.id"), nullable=False)
    nombre = db.Column(db.String(20), nullable=False)  # p.ej. "6A"
    jornada = db.Column(db.String(20), default="mañana")

    grado = db.relationship("Grado")


class Materia(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), nullable=False)
    grado_min = db.Column(db.Integer, default=0)
    grado_max = db.Column(db.Integer, default=11)
    activa = db.Column(db.Boolean, default=True)


class Asignacion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    curso_id = db.Column(db.Integer, db.ForeignKey("curso.id"), nullable=False)
    materia_id = db.Column(db.Integer, db.ForeignKey("materia.id"), nullable=False)
    docente_id = db.Column(db.Integer, db.ForeignKey("docente.id"), nullable=False)

    __table_args__ = (db.UniqueConstraint('curso_id','materia_id','docente_id', name='uq_asig_curso_materia_docente'),)

    curso = db.relationship("Curso")
    materia = db.relationship("Materia")
    docente = db.relationship("Docente")


class Periodo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), nullable=False)   # P1, P2, etc.
    peso = db.Column(db.Float, default=25.0)            # porcentaje


class Matricula(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    estudiante_id = db.Column(db.Integer, db.ForeignKey("estudiante.id"), nullable=False)
    curso_id = db.Column(db.Integer, db.ForeignKey("curso.id"), nullable=False)
    anio_lectivo = db.Column(db.Integer, nullable=False)

    __table_args__ = (db.UniqueConstraint('estudiante_id','curso_id','anio_lectivo', name='uq_matricula'),)

    estudiante = db.relationship("Estudiante")
    curso = db.relationship("Curso")


class Nota(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    estudiante_id = db.Column(db.Integer, db.ForeignKey("estudiante.id"), nullable=False)
    asignacion_id = db.Column(db.Integer, db.ForeignKey("asignacion.id"), nullable=False)
    periodo_id = db.Column(db.Integer, db.ForeignKey("periodo.id"), nullable=False)
    valor = db.Column(db.Float, nullable=False)

    __table_args__ = (db.UniqueConstraint('estudiante_id','asignacion_id','periodo_id', name='uq_nota'),)

    estudiante = db.relationship("Estudiante")
    asignacion = db.relationship("Asignacion")
    periodo = db.relationship("Periodo")


class Asistencia(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    estudiante_id = db.Column(db.Integer, db.ForeignKey("estudiante.id"), nullable=False)
    asignacion_id = db.Column(db.Integer, db.ForeignKey("asignacion.id"), nullable=False)
    fecha = db.Column(db.String(10), nullable=False)  # YYYY-MM-DD
    estado = db.Column(db.String(20), nullable=False) # presente/ausente/tarde
    observacion = db.Column(db.String(255))

    __table_args__ = (db.UniqueConstraint('estudiante_id','asignacion_id','fecha', name='uq_asistencia'),)


# -------------------- AUTH HELPERS --------------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def role_required(role_name):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role != role_name:
                flash("No autorizado para esta acción", "danger")
                return redirect(url_for("index"))
            return f(*args, **kwargs)
        return wrapper
    return decorator


from flask import send_from_directory
@app.route("/favicon.ico")
def favicon():
    return "", 204


# -------------------- ROUTES --------------------
@app.route("/")
def index():
    if current_user.is_authenticated:
        if current_user.role == "rector":
            return redirect(url_for("panel_rector"))
        else:
            return redirect(url_for("panel_docente"))
    return render_template("index.html")


@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","")
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash("Bienvenido, " + user.username, "success")
            return redirect(url_for("index"))
        flash("Credenciales inválidas", "danger")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))


# -------------------- Rector --------------------
@app.route("/rector")
@login_required
@role_required("rector")
def panel_rector():
    anio = date.today().year
    grados = Grado.query.filter_by(anio_lectivo=anio).all()
    cursos = Curso.query.join(Grado).filter(Grado.anio_lectivo==anio).count()
    estudiantes = Matricula.query.filter_by(anio_lectivo=anio).count()
    alertas = calcular_alertas_bajo_rendimiento(umbral=3.0)
    return render_template("rector/panel.html", grados=grados, cursos=cursos, estudiantes=estudiantes, alertas=alertas)


@app.route("/rector/grados", methods=["GET","POST"])
@login_required
@role_required("rector")
def grados():
    anio = date.today().year
    if request.method == "POST":
        numero = int(request.form["numero"])
        g = Grado(numero=numero, anio_lectivo=anio)
        db.session.add(g)
        db.session.commit()
        flash("Grado creado", "success")
        return redirect(url_for("grados"))
    data = Grado.query.filter_by(anio_lectivo=anio).order_by(Grado.numero).all()
    return render_template("rector/grados.html", data=data, anio=anio)


@app.route("/rector/cursos", methods=["GET","POST"])
@login_required
@role_required("rector")
def cursos():
    anio = date.today().year
    grados = Grado.query.filter_by(anio_lectivo=anio).order_by(Grado.numero).all()
    if request.method == "POST":
        grado_id = int(request.form["grado_id"])
        nombre = request.form["nombre"].strip()
        jornada = request.form.get("jornada","mañana")
        c = Curso(grado_id=grado_id, nombre=nombre, jornada=jornada)
        db.session.add(c)
        db.session.commit()
        flash("Curso creado", "success")
        return redirect(url_for("cursos"))
    data = Curso.query.join(Grado).filter(Grado.anio_lectivo==anio).order_by(Curso.id.desc()).all()
    return render_template("rector/cursos.html", data=data, grados=grados)


@app.route("/rector/materias", methods=["GET","POST"])
@login_required
@role_required("rector")
def materias():
    if request.method == "POST":
        nombre = request.form["nombre"].strip()
        grado_min = int(request.form.get("grado_min",0))
        grado_max = int(request.form.get("grado_max",11))
        m = Materia(nombre=nombre, grado_min=grado_min, grado_max=grado_max, activa=True)
        db.session.add(m)
        db.session.commit()
        flash("Materia creado", "success")
        return redirect(url_for("materias"))
    data = Materia.query.order_by(Materia.nombre).all()
    return render_template("rector/materias.html", data=data)


@app.route("/rector/docentes", methods=["GET","POST"])
@login_required
@role_required("rector")
def docentes():
    if request.method == "POST":
        nombre = request.form["nombre"].strip()
        documento = request.form["documento"].strip()
        username = request.form["username"].strip()
        password = request.form["password"].strip()
        user = User(username=username, role="docente")
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        d = Docente(user_id=user.id, nombre=nombre, documento=documento, contacto=request.form.get("contacto",""))
        db.session.add(d)
        db.session.commit()
        flash("Docente creado", "success")
        return redirect(url_for("docentes"))
    data = Docente.query.order_by(Docente.id.desc()).all()
    return render_template("rector/docentes.html", data=data)


@app.route("/rector/asignaciones", methods=["GET","POST"])
@login_required
@role_required("rector")
def asignaciones():
    anio = date.today().year
    cursos = Curso.query.join(Grado).filter(Grado.anio_lectivo==anio).order_by(Curso.id.desc()).all()
    materias = Materia.query.filter_by(activa=True).all()
    docentes = Docente.query.order_by(Docente.nombre).all()

    if request.method == "POST":
        curso_id = int(request.form["curso_id"])
        materia_id = int(request.form["materia_id"])
        docente_id = int(request.form["docente_id"])
        try:
            a = Asignacion(curso_id=curso_id, materia_id=materia_id, docente_id=docente_id)
            db.session.add(a)
            db.session.commit()
            flash("Asignación creada", "success")
        except Exception as e:
            db.session.rollback()
            flash("Error (posible duplicado curso+materia+docente)", "danger")
        return redirect(url_for("asignaciones"))

    data = Asignacion.query.order_by(Asignacion.id.desc()).all()
    return render_template("rector/asignaciones.html", data=data, cursos=cursos, materias=materias, docentes=docentes)


@app.route("/rector/estudiantes", methods=["GET","POST"])
@login_required
@role_required("rector")
def estudiantes():
    if request.method == "POST":
        e = Estudiante(
            nombre=request.form["nombre"].strip(),
            documento=request.form["documento"].strip(),
            fecha_nac=request.form.get("fecha_nac",""),
            contacto=request.form.get("contacto",""),
        )
        db.session.add(e)
        db.session.commit()
        flash("Estudiante creado", "success")
        return redirect(url_for("estudiantes"))
    data = Estudiante.query.order_by(Estudiante.id.desc()).all()
    return render_template("rector/estudiantes.html", data=data)


@app.route("/rector/matriculas", methods=["GET","POST"])
@login_required
@role_required("rector")
def matriculas():
    anio = date.today().year
    estudiantes = Estudiante.query.order_by(Estudiante.nombre).all()
    cursos = Curso.query.join(Grado).filter(Grado.anio_lectivo==anio).order_by(Curso.id.desc()).all()

    if request.method == "POST":
        estudiante_id = int(request.form["estudiante_id"])
        curso_id = int(request.form["curso_id"])
        try:
            m = Matricula(estudiante_id=estudiante_id, curso_id=curso_id, anio_lectivo=anio)
            db.session.add(m)
            db.session.commit()
            flash("Matrícula creada", "success")
        except Exception:
            db.session.rollback()
            flash("Ya existe matrícula del estudiante en el curso para este año", "warning")
        return redirect(url_for("matriculas"))

    data = Matricula.query.filter_by(anio_lectivo=anio).order_by(Matricula.id.desc()).all()
    return render_template("rector/matriculas.html", data=data, estudiantes=estudiantes, cursos=cursos, anio=anio)


@app.route("/rector/reportes")
@login_required
@role_required("rector")
def reportes():
    anio = date.today().year
    cursos = Curso.query.join(Grado).filter(Grado.anio_lectivo==anio).all()
    return render_template("rector/reportes.html", cursos=cursos, anio=anio)


@app.route("/rector/reporte_curso/<int:curso_id>")
@login_required
@role_required("rector")
def reporte_curso(curso_id):
    curso = Curso.query.get_or_404(curso_id)
    matriculas = Matricula.query.filter_by(curso_id=curso_id, anio_lectivo=curso.grado.anio_lectivo).all()
    asignaciones = Asignacion.query.filter_by(curso_id=curso_id).all()
    periodos = Periodo.query.order_by(Periodo.id).all()
    notas = {}
    for m in matriculas:
        notas[m.estudiante_id] = {}
        for a in asignaciones:
            notas[m.estudiante_id][a.id] = {}
            for p in periodos:
                n = Nota.query.filter_by(estudiante_id=m.estudiante_id, asignacion_id=a.id, periodo_id=p.id).first()
                notas[m.estudiante_id][a.id][p.id] = n.valor if n else None
    return render_template("rector/reporte_curso.html", curso=curso, matriculas=matriculas, asignaciones=asignaciones, periodos=periodos, notas=notas)


# -------------------- Docente --------------------
@app.route("/docente")
@login_required
@role_required("docente")
def panel_docente():
    asigs = Asignacion.query.filter_by(docente_id=current_user.docente.id).all()
    return render_template("docente/panel.html", asigs=asigs)


@app.route("/docente/asistencia/<int:asig_id>", methods=["GET","POST"])
@login_required
@role_required("docente")
def docente_asistencia(asig_id):
    asig = Asignacion.query.get_or_404(asig_id)
    if asig.docente.user_id != current_user.id:
        flash("No autorizado", "danger")
        return redirect(url_for("panel_docente"))
    anio = date.today().year
    matriculas = Matricula.query.filter_by(curso_id=asig.curso_id, anio_lectivo=anio).all()
    if request.method == "POST":
        fecha = request.form.get("fecha") or date.today().isoformat()
        for m in matriculas:
            estado = request.form.get(f"estado_{m.estudiante_id}", "presente")
            obs = request.form.get(f"obs_{m.estudiante_id}", "")
            a = Asistencia.query.filter_by(estudiante_id=m.estudiante_id, asignacion_id=asig_id, fecha=fecha).first()
            if not a:
                a = Asistencia(estudiante_id=m.estudiante_id, asignacion_id=asig_id, fecha=fecha, estado=estado, observacion=obs)
                db.session.add(a)
            else:
                a.estado = estado
                a.observacion = obs
        db.session.commit()
        flash("Asistencia guardada", "success")
        return redirect(url_for("docente_asistencia", asig_id=asig_id))
    fecha = request.args.get("fecha") or date.today().isoformat()
    registros = { (a.estudiante_id): a for a in Asistencia.query.filter_by(asignacion_id=asig_id, fecha=fecha).all() }
    return render_template("docente/asistencia.html", asig=asig, matriculas=matriculas, fecha=fecha, registros=registros)


@app.route("/docente/notas/<int:asig_id>", methods=["GET","POST"])
@login_required
@role_required("docente")
def docente_notas(asig_id):
    asig = Asignacion.query.get_or_404(asig_id)
    if asig.docente.user_id != current_user.id:
        flash("No autorizado", "danger")
        return redirect(url_for("panel_docente"))
    anio = date.today().year
    matriculas = Matricula.query.filter_by(curso_id=asig.curso_id, anio_lectivo=anio).all()
    periodos = Periodo.query.order_by(Periodo.id).all()
    if request.method == "POST":
        for m in matriculas:
            for p in periodos:
                key = f"nota_{m.estudiante_id}_{p.id}"
                if key in request.form and request.form[key] != "":
                    try:
                        valor = float(request.form[key])
                        if valor < 0 or valor > 5:
                            raise ValueError()
                    except ValueError:
                        flash("Notas deben estar entre 0.0 y 5.0", "warning")
                        return redirect(url_for("docente_notas", asig_id=asig_id))
                    n = Nota.query.filter_by(estudiante_id=m.estudiante_id, asignacion_id=asig_id, periodo_id=p.id).first()
                    if not n:
                        n = Nota(estudiante_id=m.estudiante_id, asignacion_id=asig_id, periodo_id=p.id, valor=valor)
                        db.session.add(n)
                    else:
                        n.valor = valor
        db.session.commit()
        flash("Notas guardadas", "success")
        return redirect(url_for("docente_notas", asig_id=asig_id))
    notas = {}
    for m in matriculas:
        notas[m.estudiante_id] = {}
        for p in periodos:
            n = Nota.query.filter_by(estudiante_id=m.estudiante_id, asignacion_id=asig_id, periodo_id=p.id).first()
            notas[m.estudiante_id][p.id] = n.valor if n else ""
    return render_template("docente/notas.html", asig=asig, matriculas=matriculas, periodos=periodos, notas=notas)


# -------------------- Helpers --------------------
def calcular_alertas_bajo_rendimiento(umbral=3.0):
    resultados = []
    periodos = Periodo.query.order_by(Periodo.id).all()
    if not periodos:
        return resultados
    for asig in Asignacion.query.all():
        anio = date.today().year
        matriculas = Matricula.query.filter_by(curso_id=asig.curso_id, anio_lectivo=anio).all()
        for m in matriculas:
            suma = 0.0
            peso_total = 0.0
            for p in periodos:
                n = Nota.query.filter_by(estudiante_id=m.estudiante_id, asignacion_id=asig.id, periodo_id=p.id).first()
                if n:
                    suma += n.valor * (p.peso/100.0)
                    peso_total += p.peso/100.0
            promedio = (suma/peso_total) if peso_total>0 else None
            if promedio is not None and promedio < umbral:
                resultados.append({
                    "estudiante": m.estudiante,
                    "curso": asig.curso,
                    "materia": asig.materia,
                    "promedio": round(promedio,2)
                })
    return resultados


def init_data():
    """Inicializa base y datos de ejemplo si están vacíos."""
    db.create_all()

    if Periodo.query.count() == 0:
        for i in range(1,5):
            db.session.add(Periodo(nombre=f"P{i}", peso=25.0))
        db.session.commit()

    if not User.query.filter_by(username="rector").first():
        rector = User(username="rector", role="rector")
        rector.set_password("admin123")
        db.session.add(rector)
        db.session.commit()

    if not User.query.filter_by(username="docente1").first():
        u = User(username="docente1", role="docente")
        u.set_password("docente123")
        db.session.add(u)
        db.session.flush()
        d = Docente(user_id=u.id, nombre="Prof. Demo", documento="DOC-1001", contacto="prof.demo@colegio.edu")
        db.session.add(d)
        db.session.commit()

    anio = date.today().year
    if Grado.query.filter_by(anio_lectivo=anio).count() == 0:
        g6 = Grado(numero=6, anio_lectivo=anio)
        db.session.add(g6); db.session.flush()
        c6a = Curso(grado_id=g6.id, nombre="6A", jornada="mañana")
        db.session.add(c6a); db.session.flush()
        m_mate = Materia(nombre="Matemáticas", grado_min=6, grado_max=11, activa=True)
        db.session.add(m_mate); db.session.flush()

        d = Docente.query.first()
        if d:
            a = Asignacion(curso_id=c6a.id, materia_id=m_mate.id, docente_id=d.id)
            db.session.add(a)

        e1 = Estudiante(nombre="Ana Pérez", documento="STU-1", fecha_nac="2011-02-10", contacto="acudiente1@correo.com")
        e2 = Estudiante(nombre="Luis Gómez", documento="STU-2", fecha_nac="2011-07-25", contacto="acudiente2@correo.com")
        db.session.add_all([e1, e2]); db.session.flush()
        db.session.add_all([Matricula(estudiante_id=e1.id, curso_id=c6a.id, anio_lectivo=anio),
                            Matricula(estudiante_id=e2.id, curso_id=c6a.id, anio_lectivo=anio)])
        db.session.commit()


@app.cli.command("initdb")
def cli_initdb():
    """Inicializa la base de datos y datos mínimos (flask initdb)."""
    with app.app_context():
        init_data()
    print("Base de datos inicializada. Usuarios: rector/admin123 y docente1/docente123")


if __name__ == "__main__":
    with app.app_context():
        init_data()
    app.run(debug=True)
