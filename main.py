import enum
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, status, Depends
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Enum, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, Session

# --- CONFIGURACIÓN DE LA BASE DE DATOS ---
DATABASE_URL = "sqlite:///datos_test.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

# --- MODELOS DE PERSISTENCIA (SQLAlchemy - Tu Diagrama ER) ---

class UsuarioModel(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    activo = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

class AlmacenModel(Base):
    __tablename__ = "almacenes"
    id = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(100), nullable=False)
    ubicacion = Column(String(255), nullable=True)
    activo = Column(Integer, default=1)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class ProductoModel(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True, autoincrement=True)
    codigo = Column(String(50), unique=True, nullable=False)
    nombre = Column(String(100), nullable=False)
    descripcion = Column(String(255), nullable=True)
    precio_compra = Column(Float, nullable=False)
    precio_venta = Column(Float, nullable=False)
    stock_minimo = Column(Integer, default=0)
    activo = Column(Integer, default=1)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class StockModel(Base):
    __tablename__ = "stock"
    id = Column(Integer, primary_key=True, autoincrement=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    almacen_id = Column(Integer, ForeignKey("almacenes.id"), nullable=False)
    cantidad = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    producto = relationship("ProductoModel")
    almacen = relationship("AlmacenModel")

class TipoMovimiento(str, enum.Enum):
    ENTRADA = "ENTRADA"
    SALIDA = "SALIDA"

class MovimientoInventarioModel(Base):
    __tablename__ = "movimientos_inventario"
    id = Column(Integer, primary_key=True, autoincrement=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    almacen_id = Column(Integer, ForeignKey("almacenes.id"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    tipo_movimiento = Column(String(20), nullable=False) # ENTRADA o SALIDA
    cantidad = Column(Integer, nullable=False)
    referencia = Column(String(100), nullable=True)
    observaciones = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

# Crear todas las tablas físicamente
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

# --- DEPENDENCIAS DE CONEXIÓN ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close() # Calidad: Aseguramos cerrar la conexión para evitar fugas de memoria

# --- ESQUEMAS DE VALIDACIÓN DE ENTRADA (Pydantic / DTOs) ---

class ProductoBase(BaseModel):
    codigo: str = Field(..., min_length=2, max_length=50)
    nombre: str = Field(..., min_length=2, max_length=100)
    descripcion: Optional[str] = None
    precio_compra: float = Field(..., ge=0.0)
    precio_venta: float = Field(..., ge=0.0)
    stock_minimo: int = Field(0, ge=0)

class MovimientoBase(BaseModel):
    producto_id: int
    almacen_id: int
    tipo_movimiento: TipoMovimiento
    cantidad: int = Field(..., gt=0) # 'gt=0' significa estrictamente mayor a 0 unidades
    referencia: Optional[str] = None
    observaciones: Optional[str] = None

# --- CAPA DE CONTROLADORES / ENDPOINTS (FastAPI) ---
app = FastAPI(title="ERP Módulo Inventario Avanzado")

@app.post("/productos/", status_code=status.HTTP_201_CREATED)
def registrar_producto(producto: ProductoBase, db: Session = Depends(get_db)):
    # Calidad: Impedir códigos de barra/identificadores duplicados en el ERP
    existe = db.query(ProductoModel).filter_by(codigo=producto.codigo).first()
    if existe:
        raise HTTPException(status_code=400, detail="El código de producto ya se encuentra registrado")
    
    nuevo_prod = ProductoModel(**producto.dict())
    db.add(nuevo_prod)
    db.commit()
    db.refresh(nuevo_prod)
    return {"id": nuevo_prod.id, "mensaje": "Producto creado con éxito"}

@app.post("/inventario/movimiento/", status_code=status.HTTP_201_CREATED)
def registrar_movimiento(movimiento: MovimientoBase, db: Session = Depends(get_db)):
    # Verificar existencia de entidades relacionadas
    prod = db.query(ProductoModel).filter_by(id=movimiento.producto_id).first()
    alm = db.query(AlmacenModel).filter_by(id=movimiento.almacen_id).first()
    if not prod or not alm:
        raise HTTPException(status_code=404, detail="Producto o Almacén no encontrado")

    # Buscar o inicializar el registro de existencias físicas de ese producto en ese almacén
    stock_registro = db.query(StockModel).filter_by(
        producto_id=movimiento.producto_id, 
        almacen_id=movimiento.almacen_id
    ).first()

    if not stock_registro:
        stock_registro = StockModel(producto_id=movimiento.producto_id, almacen_id=movimiento.almacen_id, cantidad=0)
        db.add(stock_registro)

    # --- LÓGICA CORE DE CALIDAD Y REGLAS DE NEGOCIO ---
    if movimiento.tipo_movimiento == TipoMovimiento.ENTRADA:
        stock_registro.cantidad += movimiento.cantidad
    elif movimiento.tipo_movimiento == TipoMovimiento.SALIDA:
        if stock_registro.cantidad < movimiento.cantidad:
            raise HTTPException(
                status_code=400, 
                detail=f"Stock insuficiente en almacén. Disponible: {stock_registro.cantidad}"
            )
        stock_registro.cantidad -= movimiento.cantidad

    # Persistir auditoría histórica del movimiento
    historial = MovimientoInventarioModel(
        producto_id=movimiento.producto_id,
        almacen_id=movimiento.almacen_id,
        tipo_movimiento=movimiento.tipo_movimiento.value,
        cantidad=movimiento.cantidad,
        referencia=movimiento.referencia,
        observaciones=movimiento.observaciones
    )
    
    db.add(historial)
    db.commit()
    return {"mensaje": "Movimiento asentado con éxito", "stock_actual": stock_registro.cantidad}
