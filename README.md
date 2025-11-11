
# Colegio MVP (Flask + SQLite)

Aplicación mínima para gestión escolar con dos roles:
- **Rector (admin)**: gestiona grados, cursos, materias, docentes, estudiantes, matrículas, asignaciones y reportes.
- **Docente**: registra asistencia y notas por periodo.

Incluye datos de ejemplo y usuarios demo.

## Requisitos en Windows
- **Python 3.10+** instalado (https://www.python.org/downloads/). Marque *Add Python to PATH* en el instalador.
- **Visual Studio Code** (VS Code) instalado.
- Extensiones recomendadas: *Python* y *Pylance*.

## Estructura
```
school_mvp/
  app.py
  requirements.txt
  templates/
  school.db (se crea al iniciar la app)
```

## Paso a paso (VS Code en Windows)
1. **Descargue y descomprima** este proyecto en una carpeta, por ejemplo `C:\Users\TU_USUARIO\school_mvp`.
2. Abra **VS Code** y elija **File → Open Folder...** y seleccione `school_mvp`.
3. Abra una **terminal** en VS Code: *Terminal → New Terminal*.
4. Cree un **entorno virtual**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\activate
   ```
5. Instale dependencias:
   ```powershell
   pip install -r requirements.txt
   ```
6. Inicialice la base y datos demo (dos opciones):
   ### Opción A (recomendada)
   ```powershell
   python app.py
   ```
   Esto crea la base y lanza el servidor con datos de ejemplo en `http://127.0.0.1:5000`.

   ### Opción B (si desea usar el comando de Flask)
   ```powershell
   $env:FLASK_APP="app.py"
   flask initdb
   python app.py
   ```

7. Inicie sesión en el navegador:
   - **Rector:** `rector` / `admin123`
   - **Docente:** `docente1` / `docente123`

## Uso rápido
- Como **rector**, entre al panel y cree:
  1. Grados (por ejemplo 6°).
  2. Cursos (por ejemplo 6A).
  3. Materias (Matemáticas, Inglés, etc.).
  4. Docentes (crea usuario/contraseña).
  5. Estudiantes.
  6. Matrículas (asigne estudiantes a cursos).
  7. Asignaciones (curso + materia + docente).

- Como **docente**, verá sus asignaciones y podrá:
  - Cargar **asistencia** por fecha.
  - Registrar **notas** por periodo (P1-P4; escala 0–5).

## Reportes
- Menú **Reportes** (rector) → **Reporte por curso**.
- Se abre un **HTML imprimible**. Use *Ctrl+P* y seleccione **Guardar como PDF**.

## Resetear la base
Si desea limpiar datos de prueba, cierre la app, borre `school.db` y ejecute de nuevo `python app.py` (o `flask initdb`).

## Siguientes pasos (opcional)
- CRUD completo (editar/eliminar).
- Logos y plantilla del colegio para reportes.
- Exportar CSV.
- MFA y políticas de contraseña.
- API REST y frontend separado.
