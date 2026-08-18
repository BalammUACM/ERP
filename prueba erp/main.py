from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, Float, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# --- CAPA DE PERSISTENCIA (Base de Datos / ORM) ---
Base = declarative_base()

class ProductoModel(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String, nullable=False)
    precio = Column(Float, nullable=False)
    stock = Column(Integer, nullable=False)

#engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
# Cambiamos :memory: por un nombre de archivo (ej. datos_test.db)
engine = create_engine("sqlite:///datos_test.db", connect_args={"check_same_thread": False})
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine)

# --- CAPA DE VALIDACIÓN (Concepto nuevo: DTO / Esquema) ---
# Pydantic valida que los datos que entran por la web tengan el tipo correcto antes de procesarlos.
class ProductoEsquema(BaseModel):
    nombre: str = Field(..., min_length=1)
    precio: float = Field(..., ge=0.0) # 'ge=0.0' significa Mayor o Igual a cero (Calidad de datos)
    stock: int = Field(..., ge=0)

# --- CAPA DE CONTROLADORES (API Web / Endpoints) ---
app = FastAPI(title="Módulo de Inventario ERP")

@app.post("/productos/", status_code=status.HTTP_201_CREATED)
def crear_producto(producto: ProductoEsquema):
    db = SessionLocal()
    try:
        # Inyección de datos mapeados mediante el ORM
        nuevo_producto = ProductoModel(
            nombre=producto.nombre, 
            precio=producto.precio, 
            stock=producto.stock
        )
        db.add(nuevo_producto)
        db.commit()
        db.refresh(nuevo_producto)
        return {"id": nuevo_producto.id, "mensaje": "Producto registrado con éxito"}
    finally:
        db.close() # Concepto de calidad: Siempre cerrar las conexiones para evitar fugas de memoria
