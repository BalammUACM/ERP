from fastapi.testclient import TestClient
from main import app

cliente = TestClient(app)

def test_api_crear_producto_exitoso():
    # Simulamos una petición POST al servidor web enviando un JSON
    respuesta = cliente.post("/productos/", json={"nombre": "Teclado", "precio": 45.0, "stock": 10})
    
    assert respuesta.status_code == 201
    assert "id" in respuesta.json()

def test_api_crear_producto_invalido_falla():
    # Forzamos un error de negocio enviando un precio negativo
    respuesta = cliente.post("/productos/", json={"nombre": "Mouse", "precio": -5.0, "stock": 10})
    
    # FastAPI bloquea la petición automáticamente respondiendo un error de validación (422 Unprocessable Entity)
    assert respuesta.status_code == 422
