import os
import pytest
from fastapi.testclient import TestClient
from main import app, engine, Base, AlmacenModel, ProductoModel, StockModel

# --- CONFIGURACIÓN E INICIALIZACIÓN DE PRUEBAS ---
# Limpiamos remanentes de archivos de bases de datos antes de arrancar los tests
#if os.path.exists("datos_test.db"):
 #   os.remove("datos_test.db")

# Forzamos la creación limpia de las tablas físicas del diagrama
#Base.metadata.create_all(bind=engine)

cliente = TestClient(app)

# --- ESCENARIOS DE PRUEBA UNITARIA Y DE INTEGRACIÓN ---

def test_registrar_producto_exitoso():
    """Valida el registro correcto de un producto mediante payload JSON"""
    payload = {
        "codigo": "PROD-TECLADO",
        "nombre": "Teclado Mecánico RGB",
        "descripcion": "Teclado gamer switches rojos",
        "precio_compra": 35.50,
        "precio_venta": 65.00,
        "stock_minimo": 5
    }
    respuesta = cliente.post("/productos/", json=payload)
    assert respuesta.status_code == 201
    assert "id" in respuesta.json()
    assert respuesta.json()["mensaje"] == "Producto creado con éxito"

def test_registrar_producto_duplicado_falla():
    """Calidad: El sistema debe rechazar productos con códigos ya registrados"""
    payload = {
        "codigo": "PROD-TECLADO",  # Mismo código que el test anterior
        "nombre": "Otro Teclado",
        "precio_compra": 10.0,
        "precio_venta": 20.0
    }
    respuesta = cliente.post("/productos/", json=payload)
    assert respuesta.status_code == 400
    assert respuesta.json()["detail"] == "El código de producto ya se encuentra registrado"

def test_movimiento_entrada_inventario_exitoso():
    """Valida el reabastecimiento físico incrementando el stock del almacén"""
    from main import SessionLocal
    db = SessionLocal()
    
    # Creamos un almacén de prueba directamente en la BD
    nuevo_almacen = AlmacenModel(nombre="Almacén de Pruebas", ubicacion="Nave Norte")
    db.add(nuevo_almacen)
    db.commit()
    db.refresh(nuevo_almacen)
    
    # Obtenemos el ID del producto que creamos en el primer test
    producto = db.query(ProductoModel).filter_by(codigo="PROD-TECLADO").first()
    db.close()

    # Registramos una ENTRADA de 15 unidades al almacén
    payload_movimiento = {
        "producto_id": producto.id,
        "almacen_id": nuevo_almacen.id,
        "tipo_movimiento": "ENTRADA",
        "cantidad": 15,
        "referencia": "FAC-0001",
        "observaciones": "Compra inicial a proveedor"
    }
    
    respuesta = cliente.post("/inventario/movimiento/", json=payload_movimiento)
    assert respuesta.status_code == 201
    assert respuesta.json()["stock_actual"] == 15

def test_movimiento_salida_insuficiente_falla():
    """Calidad/Regla de Negocio: No se puede retirar más inventario del disponible"""
    from main import SessionLocal
    db = SessionLocal()
    producto = db.query(ProductoModel).filter_by(codigo="PROD-TECLADO").first()
    almacen = db.query(AlmacenModel).filter_by(nombre="Almacén de Pruebas").first()
    db.close()

    # Intentamos una SALIDA de 20 unidades, pero el test anterior solo dejó 15 en stock
    payload_movimiento = {
        "producto_id": producto.id,
        "almacen_id": almacen.id,
        "tipo_movimiento": "SALIDA",
        "cantidad": 20,
        "referencia": "REM-009",
        "observaciones": "Despacho a cliente corporativo"
    }
    
    respuesta = cliente.post("/inventario/movimiento/", json=payload_movimiento)
    
    # Debe ser rechazado (Error 400 Bad Request) por falta de existencias
    assert respuesta.status_code == 400
    assert "Stock insuficiente" in respuesta.json()["detail"]
