import pytest

from app.seguridad import clave_secreta


@pytest.fixture
def sin_clave(monkeypatch):
    """Sin SECRET_KEY en el entorno durante el test (y se restaura al terminar)."""
    monkeypatch.setenv("SECRET_KEY", "temporal")   # registra el estado original...
    monkeypatch.delenv("SECRET_KEY")               # ...y la quita para el test


def test_la_clave_se_crea_y_se_guarda_en_el_env(tmp_path, sin_clave):
    archivo = tmp_path / ".env"

    clave = clave_secreta(archivo)

    assert len(clave) == 64                          # 32 bytes al azar, en hexadecimal
    assert f"SECRET_KEY={clave}\n" in archivo.read_text(encoding="utf-8")


def test_la_clave_se_reutiliza_al_volver_a_arrancar(tmp_path, sin_clave, monkeypatch):
    archivo = tmp_path / ".env"
    primera = clave_secreta(archivo)
    monkeypatch.delenv("SECRET_KEY")                 # como si la app arrancara de nuevo

    assert clave_secreta(archivo) == primera
    assert archivo.read_text(encoding="utf-8").count("SECRET_KEY=") == 1


def test_una_clave_del_entorno_tiene_prioridad(tmp_path, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "clave-del-servidor")
    archivo = tmp_path / ".env"

    assert clave_secreta(archivo) == "clave-del-servidor"
    assert not archivo.exists()                      # no crea nada


def test_no_borra_lo_que_ya_habia_en_el_env(tmp_path, sin_clave):
    archivo = tmp_path / ".env"
    archivo.write_text("OTRA_COSA=1", encoding="utf-8")   # sin salto de línea al final

    clave = clave_secreta(archivo)

    texto = archivo.read_text(encoding="utf-8")
    assert texto.startswith("OTRA_COSA=1\n")
    assert f"SECRET_KEY={clave}\n" in texto


def test_la_app_sin_clave_la_toma_del_env(tmp_path, sin_clave, monkeypatch, base_de_datos):
    # Se usa un .env temporal: el test nunca toca el .env real del proyecto.
    archivo = tmp_path / ".env"
    monkeypatch.setattr("app.ARCHIVO_ENV", archivo)
    from app import create_app

    app = create_app({"TESTING": True, "BASE_DE_DATOS": base_de_datos})

    assert len(app.config["SECRET_KEY"]) == 64
    assert app.config["SECRET_KEY"] in archivo.read_text(encoding="utf-8")


# ---------- Dirección de la base de datos (DATABASE_URL) ----------

def test_la_app_toma_la_base_de_datos_del_entorno(monkeypatch, base_de_datos):
    monkeypatch.setenv("DATABASE_URL", base_de_datos)
    from app import create_app

    app = create_app({"TESTING": True, "SECRET_KEY": "clave-de-pruebas"})

    assert app.config["BASE_DE_DATOS"] == base_de_datos


def test_sin_base_de_datos_la_app_avisa_que_falta(tmp_path, monkeypatch):
    # Ni en el entorno ni en el .env (uno temporal y vacío): error claro al arrancar.
    monkeypatch.setenv("DATABASE_URL", "temporal")
    monkeypatch.delenv("DATABASE_URL")
    monkeypatch.setattr("app.ARCHIVO_ENV", tmp_path / ".env")
    from app import create_app

    with pytest.raises(RuntimeError, match="Falta DATABASE_URL"):
        create_app({"TESTING": True, "SECRET_KEY": "clave-de-pruebas"})
